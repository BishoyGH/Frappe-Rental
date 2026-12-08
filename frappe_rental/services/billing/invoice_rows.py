"""Building and submitting the Sales Invoice rows of a booking (split from invoicing, A026)."""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.billing import billable_events, billing, billing_schedule, erpnext_sync
from frappe_rental.services.billing.invoicing import PER_MACHINE, ROW, _credit_note, _deferred, layout_of
from frappe_rental.services.operations import events
from frappe_rental.services.setup import line_text


def _new_invoice(booking, invoice_date):
	day = max(getdate(invoice_date), getdate(nowdate()))
	si = frappe.new_doc("Sales Invoice")
	si.update(
		{
			"customer": booking.customer,
			"company": booking.company,
			"currency": booking.currency,
			"posting_date": day,
			"set_posting_time": 1,
			"due_date": day,
			"rental_booking": booking.name,
			"ignore_pricing_rule": 1,
			"taxes_and_charges": booking.taxes_and_charges,
		}
	)
	if booking.cost_center and si.meta.has_field("cost_center"):
		si.cost_center = booking.cost_center
	return si


def invoice_row(row_name: str) -> str | None:
	"""Bill one schedule row. Safe to call twice; returns the invoice (existing or new)."""
	locked = frappe.db.sql(
		f"select name, parent, status, sales_invoice from `tab{ROW}` where name=%s for update",
		row_name,
		as_dict=True,
	)
	if not locked:
		return None
	if locked[0].status != "Planned":
		return locked[0].sales_invoice
	existing = frappe.db.get_value("Sales Invoice", {"rental_billing_row": row_name, "docstatus": ["<", 2]})
	booking = frappe.get_doc("Rental Booking", locked[0].parent)
	row = next(r for r in booking.billing_schedule if r.name == row_name)
	if existing:
		name = existing
	elif flt(row.amount) < 0:
		name = _credit_note(booking, row)
	elif _is_whole_booking(booking, row):
		name = erpnext_sync.make_sales_invoice(booking, submit=_submit())
		frappe.db.set_value("Sales Invoice", name, "rental_billing_row", row_name)
	else:
		name = _period_invoice(booking, row)
	status = "Credited" if flt(row.amount) < 0 else "Invoiced"
	frappe.db.set_value(ROW, row_name, {"status": status, "sales_invoice": name})
	return name


def _submit() -> bool:
	value = frappe.db.get_single_value("Rental Settings", "submit_scheduled_invoices")
	return value is None or bool(value)


def _is_whole_booking(booking, row) -> bool:
	return (
		not row.get("extra_label")
		and len(booking.billing_schedule) == 1
		and flt(row.amount) == flt(booking.net_total)
	)


def _append_row(si, booking, row, tag_lines: bool = False, only_line: str | None = None) -> list[str]:
	"""Add one schedule row's items (split by line amount) and its due events. Returns event names."""
	if row.get("extra_label"):
		return _append_extra_row(si, booking, row, tag_lines)
	account = erpnext_sync._income_account(booking)
	lines = erpnext_sync._item_rows(booking, (row.period_from, row.period_to))
	precision = billing._precision(booking)
	amounts = billing_schedule._split([flt(r["rate"]) for r in lines], flt(row.amount), precision)
	first_line = booking.lines[0].name if booking.lines else None
	period = _("{0} to {1}").format(row.period_from, row.period_to)
	templated = bool(line_text.template_for("rent", booking.get("rental_contract"), booking.rental_type))
	tags = {"rental_booking": booking.name, "rental_billing_row": row.name} if tag_lines else {}
	for line, amount in zip(lines, amounts, strict=True):
		if not amount:
			continue
		mine = line.get("rental_booking_line") or first_line  # charges ride on the first machine's invoice
		if only_line and mine != only_line:
			continue
		prefix = f"{booking.name}: " if tag_lines else ""
		text = line["description"] if templated else f"{line['description']}, {period}"
		item = {**line, "rate": amount, "description": f"{prefix}{text}", **tags}
		if account and line.get("rental_booking_line"):
			item["income_account"] = account
		if booking.cost_center:
			item["cost_center"] = booking.cost_center
		item.update(_deferred(booking, row))
		si.append("items", item)
	if only_line and only_line != first_line:
		return []
	before = len(si.items)
	extras = billable_events.append_to_invoice(
		si, booking, billable_events.pending(booking.name, row.invoice_date)
	)
	for item in si.items[before:]:
		item.update(tags)
	return extras


def _append_extra_row(si, booking, row, tag_lines: bool) -> list[str]:
	"""F050: a recurring extra bills as one line with its own description and amount."""
	extra = next((e for e in booking.recurring_extras if e.description == row.extra_label), None)
	prefix = f"{booking.name}: " if tag_lines else ""
	item = {
		"item_code": erpnext_sync._charge_item(extra.charge if extra else None),
		"description": f"{prefix}{row.extra_label}, "
		+ _("{0} to {1}").format(row.period_from, row.period_to),
		"qty": 1,
		"rate": flt(row.amount),
	}
	if tag_lines:
		item.update({"rental_booking": booking.name, "rental_billing_row": row.name})
	if booking.cost_center:
		item["cost_center"] = booking.cost_center
	item.update(_deferred(booking, row))
	si.append("items", item)
	return []


def _period_invoice(booking, row) -> str:
	"""One invoice for the row; a Per machine contract (F299) gets one for each machine line of the booking."""
	lines = [None]
	if len(booking.lines) > 1 and layout_of(booking.get("rental_contract")) == PER_MACHINE:
		lines = [line.name for line in booking.lines]
	first = None
	for only in lines:
		name = _one_period_invoice(booking, row, only)
		first = first or name
	return first


def _one_period_invoice(booking, row, only_line=None) -> str:
	si = _new_invoice(booking, row.invoice_date)
	si.rental_billing_row = row.name
	extras = _append_row(si, booking, row, only_line=only_line)
	for tax in compat.template_taxes(booking.taxes_and_charges):
		si.append("taxes", tax)
	si.flags.ignore_permissions = True  # system job billing a confirmed booking on its schedule
	si.insert()
	billable_events.mark_invoiced(extras, si.name)
	if _submit():
		si.submit()
		events.emit(
			"invoice_created",
			si,
			key=f"{row.period_from}:{only_line}" if only_line else str(row.period_from),
			extra={"rental_booking": booking.name},
		)
	return si.name


BATCH_SCHEDULES = ("Weekly", "Monthly")
