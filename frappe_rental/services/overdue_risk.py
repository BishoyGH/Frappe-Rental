"""Smart overdue prediction for customers (F248).

A transparent 0 to 100 risk score from the customer's own invoice history, so staff can see why:

- open overdue invoices (25 points each, at most 50),
- days the oldest open invoice is overdue (1 point a day, at most 30),
- share of past invoice payments made more than ``LATE_DAYS`` after the due date (up to 20 points).

Level: Low under 25, Medium under 60, otherwise High. Read only.
"""

import frappe
from frappe import _
from frappe.utils import date_diff, flt, nowdate

LATE_DAYS = 3


def level(score: float) -> str:
	return "Low" if score < 25 else "Medium" if score < 60 else "High"


def score(customer: str, today=None) -> dict:
	if not frappe.has_permission("Customer", "read", customer):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	today = today or nowdate()
	open_rows = frappe.get_all(
		"Sales Invoice",
		filters={
			"customer": customer,
			"docstatus": 1,
			"outstanding_amount": [">", 0],
			"due_date": ["<", today],
		},
		fields=["name", "due_date", "outstanding_amount"],
	)
	oldest = max((date_diff(today, r.due_date) for r in open_rows), default=0)
	paid = frappe.db.sql(
		"""select per.reference_name, per.due_date, pe.posting_date from `tabPayment Entry Reference` per
		join `tabPayment Entry` pe on pe.name = per.parent
		where pe.docstatus = 1 and pe.party_type = 'Customer' and pe.party = %s
		and per.reference_doctype = 'Sales Invoice' and per.due_date is not null""",
		customer,
		as_dict=True,
	)
	late = [r for r in paid if date_diff(r.posting_date, r.due_date) > LATE_DAYS]
	late_share = len(late) / len(paid) if paid else 0
	points = min(25 * len(open_rows), 50) + min(oldest, 30) + round(20 * late_share)
	points = min(points, 100)
	return {
		"customer": customer,
		"score": points,
		"level": level(points),
		"open_overdue": len(open_rows),
		"overdue_amount": flt(sum(flt(r.outstanding_amount) for r in open_rows), 2),
		"oldest_days_overdue": oldest,
		"payments": len(paid),
		"late_payments": len(late),
	}


def ranking(limit: int = 20, today=None) -> list[dict]:
	"""Customers with open or past late invoices, highest risk first."""
	if not frappe.has_permission("Sales Invoice", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	customers = frappe.get_all(
		"Rental Booking", filters={"docstatus": 1}, pluck="customer", distinct=True, limit=500
	)
	rows = [score(c, today) for c in customers if frappe.has_permission("Customer", "read", c)]
	rows = [r for r in rows if r["score"] > 0]
	rows.sort(key=lambda r: (-r["score"], r["customer"]))
	return rows[: max(1, min(int(limit), 100))]
