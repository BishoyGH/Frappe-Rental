"""Customer statement of account and payment reminders (F039, F040).

The statement lists a customer's open rental invoices (submitted, outstanding, linked to a booking
directly or through a consolidated line) with ageing buckets. Dunning fires one ``payment_reminder`` event
per invoice per stage (days past due), so a rerun never sends a reminder twice.
"""

import frappe
from frappe import _
from frappe.utils import date_diff, flt, getdate, nowdate

from frappe_rental.services.core import checkout
from frappe_rental.services.operations import events

BUCKETS = (("current", None, 0), ("1_30", 1, 30), ("31_60", 31, 60), ("61_90", 61, 90), ("over_90", 91, None))
STAGES = (1, 7, 14, 30)  # days past due that trigger a reminder


def bucket_for(days_overdue: int) -> str:
	for name, low, high in BUCKETS:
		if (low is None or days_overdue >= low) and (high is None or days_overdue <= high):
			return name
	return "over_90"


def _rental_invoice_names(customer: str) -> list[str]:
	direct = frappe.get_all(
		"Sales Invoice",
		filters={"customer": customer, "docstatus": 1, "rental_booking": ["is", "set"]},
		pluck="name",
	)
	lines = frappe.get_all(
		"Sales Invoice Item",
		filters={"rental_booking": ["is", "set"], "parenttype": "Sales Invoice"},
		pluck="parent",
	)
	if lines:
		lines = frappe.get_all(
			"Sales Invoice",
			filters={"name": ["in", list(set(lines))], "customer": customer, "docstatus": 1},
			pluck="name",
		)
	return sorted(set(direct) | set(lines))


def statement(customer: str, as_of=None) -> dict:
	"""Open invoices of ``customer`` with days overdue and ageing totals. No permission check here."""
	as_of = getdate(as_of or nowdate())
	names = _rental_invoice_names(customer)
	rows = []
	if names:
		rows = frappe.get_all(
			"Sales Invoice",
			filters={"name": ["in", names], "outstanding_amount": ["!=", 0]},
			fields=[
				"name",
				"posting_date",
				"due_date",
				"currency",
				"grand_total",
				"outstanding_amount",
				"is_return",
			],
			order_by="due_date asc",
		)
	totals = {b[0]: 0.0 for b in BUCKETS}
	for row in rows:
		row["days_overdue"] = max(0, date_diff(as_of, row.due_date or row.posting_date))
		row["bucket"] = bucket_for(row["days_overdue"])
		totals[row["bucket"]] += flt(row.outstanding_amount)
	return {
		"customer": customer,
		"as_of": str(as_of),
		"invoices": rows,
		"buckets": {k: flt(v, 2) for k, v in totals.items()},
		"total_outstanding": flt(sum(flt(r.outstanding_amount) for r in rows), 2),
	}


def mine() -> list[dict]:
	"""Statements for every customer the signed-in user acts for (read as the system, scoped by customer)."""
	customers = checkout.my_customers()
	with checkout._as_system():
		return [statement(c) for c in customers]


def send_reminders(as_of=None, stages=STAGES) -> int:
	"""Daily job: fire ``payment_reminder`` once for each overdue invoice and stage reached."""
	as_of = getdate(as_of or nowdate())
	fired = 0
	overdue = frappe.get_all(
		"Sales Invoice",
		filters={
			"docstatus": 1,
			"outstanding_amount": [">", 0],
			"is_return": 0,
			"due_date": ["<", as_of],
			"rental_booking": ["is", "set"],
		},
		pluck="name",
	)
	for name in overdue:
		invoice = frappe.get_doc("Sales Invoice", name)
		days = date_diff(as_of, invoice.due_date)
		stage = max((s for s in stages if days >= s), default=None)
		if stage is None:
			continue
		if events.emit(
			"payment_reminder", invoice, key=str(stage), extra={"days_overdue": days, "stage": stage}
		):
			fired += 1
	return fired


def check_permission(customer: str) -> None:
	if not frappe.has_permission("Sales Invoice", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if not frappe.has_permission("Customer", "read", customer):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
