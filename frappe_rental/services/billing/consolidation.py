"""Batch days and consolidated invoices (split from invoicing, A026)."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.billing import billable_events
from frappe_rental.services.billing.invoice_rows import BATCH_SCHEDULES, _append_row, _new_invoice, _submit
from frappe_rental.services.billing.invoicing import COMBINED, ROW, layout_of
from frappe_rental.services.operations import events


def batch_schedule(customer: str) -> str:
	"""F049: the customer's invoice batch schedule (Weekly, Monthly) or an empty string for per-run billing."""
	value = frappe.db.get_value("Customer", customer, "rental_invoice_batch") or ""
	return value if value in BATCH_SCHEDULES else ""


def is_batch_day(schedule: str, day) -> bool:
	"""Weekly batches go out on Mondays, Monthly batches on the 1st."""
	day = getdate(day)
	return day.weekday() == 0 if schedule == "Weekly" else day.day == 1


def consolidates(customer: str) -> bool:
	return bool(frappe.db.get_value("Customer", customer, "rental_consolidate_invoices"))


def consolidated_invoice(row_names: list[str], today=None) -> str | None:
	"""Bill several due period rows of one customer on one invoice. Safe to run twice."""
	rows = []
	for name in row_names:
		locked = frappe.db.sql(
			f"select name, parent, status from `tab{ROW}` where name=%s for update", name, as_dict=True
		)
		if not locked or locked[0].status != "Planned":
			continue
		if frappe.db.exists("Sales Invoice Item", {"rental_billing_row": name, "docstatus": ["<", 2]}):
			continue
		booking = frappe.get_doc("Rental Booking", locked[0].parent)
		rows.append((booking, next(r for r in booking.billing_schedule if r.name == name)))
	if not rows:
		return None
	first = rows[0][0]
	keys = {(b.customer, b.company, b.currency, b.taxes_and_charges or "") for b, _r in rows}
	if len(keys) > 1:
		frappe.throw(_("Consolidated rows must share customer, company, currency and taxes"))
	si = _new_invoice(first, today or nowdate())
	si.rental_booking = None
	if si.meta.has_field("cost_center"):
		si.cost_center = None  # bookings may sit in different cost centres; items keep their own
	extras = []
	for booking, row in rows:
		extras += _append_row(si, booking, row, tag_lines=True)
	contract = first.get("rental_contract")
	if (
		contract
		and layout_of(contract) == COMBINED
		and len({b.get("rental_contract") for b, _r in rows}) == 1
	):
		extras += billable_events.append_to_invoice(
			si, first, billable_events.pending_contract(contract, today or nowdate())
		)
	for tax in compat.template_taxes(first.taxes_and_charges):
		si.append("taxes", tax)
	si.flags.ignore_permissions = True  # system job billing confirmed bookings on their schedules
	si.insert()
	billable_events.mark_invoiced(extras, si.name)
	for _b, row in rows:
		frappe.db.set_value(ROW, row.name, {"status": "Invoiced", "sales_invoice": si.name})
	if _submit():
		si.submit()
		events.emit("invoice_created", si, extra={"rental_bookings": sorted({b.name for b, _r in rows})})
	return si.name
