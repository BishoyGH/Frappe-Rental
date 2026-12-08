"""Partial and instalment payment plans on a booking (F059).

A plan splits an amount (by default the booking total) into dated instalments. Staff record each payment
against its instalment; the plan completes when all are paid. A daily job marks late instalments Overdue and
raises one ``payment_reminder`` event per instalment. The plan tracks what is owed; the money itself is still
collected through the usual invoices and Payment Entries, whose reference is stored on the instalment.
"""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, cint, flt, getdate, today

DOCTYPE = "Rental Payment Plan"
EVERY = {"Week": lambda d, i: add_days(d, 7 * i), "Month": lambda d, i: add_months(d, i)}


def validate_payment_plan(doc) -> None:
	if not doc.instalments:
		frappe.throw(_("A payment plan needs at least one instalment"))
	for row in doc.instalments:
		if flt(row.amount) <= 0:
			frappe.throw(_("Instalment {0}: amount must be greater than zero").format(row.idx))
	if flt(sum(flt(r.amount) for r in doc.instalments), 2) != flt(doc.total, 2):
		frappe.throw(
			_("The instalments add up to {0}, not {1}").format(
				sum(flt(r.amount) for r in doc.instalments), doc.total
			)
		)
	_refresh(doc)


def _refresh(doc) -> None:
	doc.paid = flt(sum(flt(r.amount) for r in doc.instalments if r.status == "Paid"), 2)
	doc.balance = flt(flt(doc.total) - doc.paid, 2)
	if doc.status != "Cancelled":
		doc.status = "Completed" if doc.instalments and doc.balance <= 0.005 else "Active"


def split(total: float, count: int) -> list[float]:
	"""Equal parts rounded to cents; the last part takes the rounding difference."""
	count = cint(count)
	if count < 1 or count > 60:
		frappe.throw(_("Choose between 1 and 60 instalments"))
	part = flt(flt(total) / count, 2)
	parts = [part] * count
	parts[-1] = flt(flt(total, 2) - part * (count - 1), 2)
	return parts


def create(booking: str, count: int, first_due, every: str = "Month", total: float | None = None) -> str:
	if every not in EVERY:
		frappe.throw(_("Instalments are Weekly or Monthly"))
	if frappe.db.exists(DOCTYPE, {"booking": booking, "status": "Active"}):
		frappe.throw(_("This booking already has an active payment plan"))
	amount = flt(total) if total else flt(frappe.db.get_value("Rental Booking", booking, "grand_total"))
	if amount <= 0:
		frappe.throw(_("There is nothing to split into instalments"))
	start = getdate(first_due)
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"booking": booking,
			"total": amount,
			"instalments": [
				{"due_date": EVERY[every](start, i), "amount": part}
				for i, part in enumerate(split(amount, count))
			],
		}
	)
	doc.insert()
	return doc.name


def mark_paid(name: str, idx: int, reference: str | None = None, paid_on=None) -> dict:
	"""Record that instalment ``idx`` (1-based) was paid. Paying twice changes nothing."""
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status == "Cancelled":
		frappe.throw(_("This payment plan was cancelled"))
	row = next((r for r in doc.instalments if r.idx == cint(idx)), None)
	if not row:
		frappe.throw(_("Instalment {0} does not exist").format(idx))
	if row.status != "Paid":
		row.status = "Paid"
		row.paid_on = getdate(paid_on) if paid_on else getdate(today())
		row.reference = reference
		doc.save()
	return {"status": doc.status, "paid": doc.paid, "balance": doc.balance}


def cancel(name: str) -> None:
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status == "Completed":
		frappe.throw(_("A completed plan cannot be cancelled"))
	doc.status = "Cancelled"
	doc.save()


def mark_overdue(on_date=None) -> int:
	"""Daily: Due instalments past their date become Overdue, with one reminder event each."""
	from frappe_rental.services.operations import events

	day = getdate(on_date or today())
	count = 0
	for name in frappe.get_all(DOCTYPE, filters={"status": "Active"}, pluck="name"):
		doc = frappe.get_doc(DOCTYPE, name)
		changed = False
		for row in doc.instalments:
			if row.status == "Due" and getdate(row.due_date) < day:
				row.status = "Overdue"
				changed = True
				count += 1
				events.emit("payment_reminder", doc, key=f"instalment-{row.idx}")
		if changed:
			doc.save()
	return count
