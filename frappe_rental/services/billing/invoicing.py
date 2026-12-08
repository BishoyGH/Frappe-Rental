"""Scheduled invoicing (T23, D6 rules 2 and 8).

A daily job turns due Rental Billing Schedule rows into Sales Invoices.

- Idempotency: each row is locked (`SELECT ... FOR UPDATE`) and re-read before it is billed, and the
  invoice stores the row in `rental_billing_row`. A rerun, or a second worker, finds the row Invoiced
  (or the existing invoice) and creates nothing.
- A one-off row that bills the whole booking reuses the T16 path (invoice made from the Sales Order).
  Every other row gets its own invoice: one item per booking line, split pro-rata by line amount.
- Negative rows (a shortening below what was billed) become credit notes against the last invoice.
- Email goes out through the `invoice_created` event (T31 Notification "Rental: invoice").
- `reschedule()` handles extension, shortening and early return on a confirmed booking: un-invoiced
  rows are rebuilt and over-billing is credited. Posted invoices are never edited.
Grouping: one invoice per booking, unless the customer has `rental_consolidate_invoices` (T50): then
all of that customer's due period rows in a run go on one invoice per invoice month, company,
currency and tax template, each item carrying its booking and billing row (Sales Invoice Item `rental_booking`,
`rental_billing_row`). Whole-booking and credit rows stay per booking.
F049: a customer with `rental_invoice_batch` (Weekly or Monthly) is billed in batches: due period rows wait
until the batch day (Monday, or the 1st) and then go out on one invoice, so the invoice email arrives on that
schedule. Rows keep their own dates; nothing is lost, only held.
"""

import frappe
from frappe import _
from frappe.utils import flt, get_datetime, getdate, nowdate

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.billing import billable_events, billing, erpnext_sync
from frappe_rental.services.operations import events

ROW = "Rental Billing Schedule"
PER_MACHINE = "Per machine"
SEPARATE = "Rent and over copies separate"
COMBINED = "Combined"


def layout_of(contract: str | None) -> str:
	"""F299: how the contract wants its invoices laid out (Standard, Per machine, Separate, Combined)."""
	if not contract:
		return "Standard"
	return frappe.db.get_value("Rental Contract", contract, "invoice_layout") or "Standard"


def run_due_invoices(today=None) -> list[str]:
	"""Scheduler (daily): invoice every Planned row due on or before `today`. Returns invoice names."""
	today = getdate(today or nowdate())
	rows = frappe.get_all(
		ROW,
		filters={"parenttype": "Rental Booking", "status": "Planned", "invoice_date": ["<=", today]},
		fields=["name", "parent", "invoice_date"],
		order_by="invoice_date asc, idx asc",
	)
	made, groups = [], {}
	for row in rows:
		b = frappe.db.get_value(
			"Rental Booking",
			row.parent,
			["docstatus", "customer", "company", "currency", "taxes_and_charges", "rental_contract"],
			as_dict=True,
		)
		if not b or b.docstatus != 1:
			continue
		schedule = batch_schedule(b.customer)
		if layout_of(b.rental_contract) in (SEPARATE, COMBINED) and _is_period_row(row.name):
			if schedule and not is_batch_day(schedule, today):
				continue  # F049: held until the customer's batch day
			month = str(row.invoice_date)[:7]
			key = (
				b.customer,
				f"contract {b.rental_contract} {month}",
				b.company,
				b.currency,
				b.taxes_and_charges or "",
			)
			groups.setdefault(key, []).append(row.name)
			continue
		if schedule and _is_period_row(row.name):
			if not is_batch_day(schedule, today):
				continue  # F049: held until the customer's batch day
			key = (b.customer, f"batch {today}", b.company, b.currency, b.taxes_and_charges or "")
			groups.setdefault(key, []).append(row.name)
			continue
		if consolidates(b.customer) and _is_period_row(row.name):
			month = str(row.invoice_date)[:7]
			key = (b.customer, month, b.company, b.currency, b.taxes_and_charges or "")
			groups.setdefault(key, []).append(row.name)
			continue
		frappe.db.savepoint("rental_invoice_row")
		try:
			name = invoice_row(row.name)
		except Exception:
			frappe.db.rollback(save_point="rental_invoice_row")  # one bad row never undoes the others
			frappe.log_error(title=_("Rental invoicing failed for {0}").format(row.parent))
			continue
		if name:
			made.append(name)
	for key, names in groups.items():
		frappe.db.savepoint("rental_invoice_group")
		try:
			name = consolidated_invoice(names, today)
		except Exception:
			frappe.db.rollback(save_point="rental_invoice_group")
			frappe.log_error(title=_("Consolidated rental invoicing failed for {0}").format(key[0]))
			continue
		if name:
			made.append(name)
	made += _bill_leftover_events(today)
	return made


def preview(today=None) -> list[dict]:
	"""What ``run_due_invoices`` would bill on ``today``, one entry per Planned row. Creates nothing."""
	today = getdate(today or nowdate())
	rows = frappe.get_all(
		ROW,
		filters={"parenttype": "Rental Booking", "status": "Planned", "invoice_date": ["<=", today]},
		fields=["name", "parent", "invoice_date", "amount"],
		order_by="invoice_date asc, idx asc",
	)
	out = []
	for row in rows:
		b = frappe.db.get_value(
			"Rental Booking", row.parent, ["docstatus", "customer", "currency"], as_dict=True
		)
		if not b or b.docstatus != 1:
			continue
		out.append(
			{
				"row": row.name,
				"booking": row.parent,
				"customer": b.customer,
				"currency": b.currency,
				"invoice_date": row.invoice_date,
				"amount": flt(row.amount),
				"consolidated": bool(
					(consolidates(b.customer) or batch_schedule(b.customer)) and _is_period_row(row.name)
				),
				"held": bool(
					batch_schedule(b.customer)
					and _is_period_row(row.name)
					and not is_batch_day(batch_schedule(b.customer), today)
				),
			}
		)
	return out


def _is_period_row(row_name: str) -> bool:
	"""A positive row that is not the whole booking (those keep their own invoice path)."""
	row = frappe.db.get_value(ROW, row_name, ["parent", "amount"], as_dict=True)
	if flt(row.amount) <= 0:
		return False
	count = frappe.db.count(ROW, {"parent": row.parent, "parenttype": "Rental Booking"})
	total = frappe.db.get_value("Rental Booking", row.parent, "net_total")
	return not (count == 1 and flt(row.amount) == flt(total))


def _bill_leftover_events(today) -> list[str]:
	"""Pending events on confirmed bookings with no planned row left get an invoice of their own."""
	bookings = frappe.get_all(
		"Rental Billable Event",
		filters={"status": "Pending", "event_date": ["<=", today], "rental_booking": ["is", "set"]},
		pluck="rental_booking",
		distinct=True,
	)
	made = []
	for name in frappe.get_all(
		"Rental Billable Event",
		filters={
			"status": "Pending",
			"event_date": ["<=", today],
			"rental_booking": ["is", "not set"],
			"rental_contract": ["is", "set"],
		},
		pluck="rental_contract",
		distinct=True,
	):
		if layout_of(name) == COMBINED and _has_planned_rent(name):
			continue  # F299: the next rent invoice of the contract carries them
		frappe.db.savepoint("rental_invoice_contract")
		try:
			sis = invoice_contract_events_all(name, today)
		except Exception:
			frappe.db.rollback(save_point="rental_invoice_contract")
			frappe.log_error(title=_("Rental contract charges failed for {0}").format(name))
			continue
		made += sis
	for name in bookings:
		if frappe.db.get_value("Rental Booking", name, "docstatus") != 1:
			continue
		if frappe.db.exists(ROW, {"parent": name, "parenttype": "Rental Booking", "status": "Planned"}):
			continue
		frappe.db.savepoint("rental_invoice_events")
		try:
			si = invoice_events(frappe.get_doc("Rental Booking", name), today)
		except Exception:
			frappe.db.rollback(save_point="rental_invoice_events")
			frappe.log_error(title=_("Rental event invoicing failed for {0}").format(name))
			continue
		if si:
			made.append(si)
	return made


def invoice_events(booking, today=None) -> str | None:
	"""Bill the booking's due Pending events on one invoice. Returns it, or None if nothing was due."""
	names = billable_events.pending(booking.name, today)
	if not names:
		return None
	si = _new_invoice(booking, today or nowdate())
	billable_events.append_to_invoice(si, booking, names)
	for tax in compat.template_taxes(booking.taxes_and_charges):
		si.append("taxes", tax)
	si.flags.ignore_permissions = True  # events queued by permitted operations on a confirmed booking
	si.insert()
	billable_events.mark_invoiced(names, si.name)
	if _submit():
		si.submit()
		events.emit("invoice_created", si, extra={"rental_booking": booking.name})
	return si.name


def _has_planned_rent(contract: str) -> bool:
	return bool(
		frappe.db.sql(
			"""select 1 from `tabRental Billing Schedule` r join `tabRental Booking` b on b.name=r.parent
			where r.parenttype='Rental Booking' and r.status='Planned' and b.docstatus=1
			and b.rental_contract=%s limit 1""",
			contract,
		)
	)


def invoice_contract_events(contract: str, today=None) -> str | None:
	"""Bill a contract's own Pending charges (termination fees, over-use). Returns the first invoice."""
	made = invoice_contract_events_all(contract, today)
	return made[0] if made else None


def invoice_contract_events_all(contract: str, today=None) -> list[str]:
	"""Bill a contract's own Pending charges on one invoice, or one per machine for a Per machine contract (F299)."""
	today = getdate(today or nowdate())
	rows = frappe.db.sql(
		"""select name, rental_unit from `tabRental Billable Event` where rental_contract=%s and status='Pending'
		and coalesce(rental_booking, '')='' and event_date<=%s order by event_date, creation for update""",
		(contract, today),
	)
	if not rows:
		return []
	groups: dict = {}
	per_machine = layout_of(contract) == PER_MACHINE
	for name, unit in rows:
		groups.setdefault(unit if per_machine else None, []).append(name)
	doc = frappe.get_doc("Rental Contract", contract)
	made = []
	for names in groups.values():
		holder = frappe._dict(
			name=None,
			customer=doc.customer,
			company=doc.company,
			currency=doc.currency,
			cost_center=None,
			taxes_and_charges=None,
		)
		si = _new_invoice(holder, today)
		si.rental_booking = None
		billable_events.append_to_invoice(si, holder, names)
		si.flags.ignore_permissions = (
			True  # contract charges queued by a permitted termination or period close
		)
		si.insert()
		billable_events.mark_invoiced(names, si.name)
		if _submit():
			si.submit()
			events.emit("invoice_created", si, extra={"rental_contract": contract})
		made.append(si.name)
	return made


def on_confirm(booking) -> None:
	"""Booking submitted: date "At confirmation" rows today, then bill what is due if Settings auto-invoice."""
	today = getdate(nowdate())
	plan = billing.resolve_plan(booking)
	for r in booking.billing_schedule:
		if (
			r.status == "Planned"
			and r.idx == 1
			and (plan.get("timing") == "At confirmation" or plan.get("first_invoice") == "At confirmation")
		):
			frappe.db.set_value(ROW, r.name, "invoice_date", min(getdate(r.invoice_date), today))
	if not frappe.db.get_single_value("Rental Settings", "auto_invoice"):
		return
	due = frappe.get_all(
		ROW,
		filters={
			"parent": booking.name,
			"parenttype": "Rental Booking",
			"status": "Planned",
			"invoice_date": ["<=", today],
		},
		pluck="name",
		order_by="idx asc",
	)
	for name in due:
		invoice_row(name)
	if not due and not booking.billing_schedule:
		erpnext_sync.make_sales_invoice(booking)


def reschedule(booking, to_datetime=None, net_total=None) -> list[dict]:
	"""Extension, shortening or early return on a confirmed booking.

	Rebuilds un-invoiced rows for the new end and total, keeps invoiced rows, and credits at once
	when more was invoiced than the new total. Returns the new rows.
	"""
	if booking.docstatus != 1:
		frappe.throw(_("Reschedule applies to confirmed bookings; edit the draft instead"))
	if to_datetime:
		booking.db_set("to_datetime", get_datetime(to_datetime), update_modified=False)
	if net_total is not None:
		booking.db_set("net_total", flt(net_total), update_modified=False)
	planned = [r.name for r in booking.billing_schedule if r.status == "Planned"]
	billing.update_schedule(booking, force=True)
	for name in planned:
		frappe.db.delete(ROW, name)
	for idx, r in enumerate(booking.billing_schedule, 1):
		r.idx = idx
		if r.status == "Planned":
			r.parent, r.parenttype, r.parentfield = booking.name, "Rental Booking", "billing_schedule"
			r.name = frappe.generate_hash(length=10)
			r.db_insert()
		else:
			r.db_update()
	new = [r for r in booking.billing_schedule if r.status == "Planned"]
	for r in new:
		if flt(r.amount) < 0:
			invoice_row(r.name)
	return [r.as_dict() for r in new]


def _deferred(booking, row) -> dict:
	"""D5.4: advance-billed periods recognise income over the service dates when the type enables it."""
	if not frappe.db.get_value("Rental Type", booking.rental_type, "enable_deferred_revenue"):
		return {}
	account = frappe.get_cached_value("Company", booking.company, "default_deferred_revenue_account")
	if not account:
		return {}
	return {
		"enable_deferred_revenue": 1,
		"deferred_revenue_account": account,
		"service_start_date": row.period_from,
		"service_end_date": row.period_to,
	}


def _credit_note(booking, row) -> str:
	against = frappe.get_all(
		"Sales Invoice",
		filters={"rental_booking": booking.name, "docstatus": 1, "is_return": 0},
		order_by="posting_date desc, creation desc",
		pluck="name",
		limit=1,
	)
	if not against:
		frappe.throw(_("Nothing invoiced on {0} to credit").format(booking.name))
	note = compat.make_credit_note(against[0])
	note.rental_booking = booking.name
	note.rental_billing_row = row.name
	keep = note.items[0]
	keep.qty = -1
	keep.rate = abs(flt(row.amount))
	keep.description = row.adjustment_note or _("Credit for {0}").format(booking.name)
	note.set("items", [keep])
	note.flags.ignore_permissions = True  # credit raised by a permitted booking change
	note.insert()
	note.submit()
	return note.name


# Split modules: their public names stay reachable here for existing callers.
from frappe_rental.services.billing.consolidation import (  # noqa: E402, F401
	batch_schedule,
	consolidated_invoice,
	consolidates,
	is_batch_day,
)
from frappe_rental.services.billing.invoice_rows import (  # noqa: E402, F401
	BATCH_SCHEDULES,
	_append_extra_row,
	_append_row,
	_is_whole_booking,
	_new_invoice,
	_one_period_invoice,
	_period_invoice,
	_submit,
	invoice_row,
)
