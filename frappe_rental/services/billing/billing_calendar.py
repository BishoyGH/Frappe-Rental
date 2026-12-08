"""Billing calendar (F048): planned invoices from booking schedules, by date, with day totals.

Reads the Planned rows of ``Rental Billing Schedule`` on submitted bookings. Needs read access to both
bookings and invoices, as the figures are what staff will bill.
"""

from collections import defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, today

MAX_DAYS = 366


def check_permission() -> None:
	if not (
		frappe.has_permission("Rental Booking", "read") and frappe.has_permission("Sales Invoice", "read")
	):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def calendar(from_date=None, to_date=None, customer: str | None = None) -> dict:
	start = getdate(from_date or today())
	end = getdate(to_date or add_days(start, 30))
	if end < start:
		frappe.throw(_("The end date must be on or after the start date"))
	if (end - start) > timedelta(days=MAX_DAYS):
		frappe.throw(_("Pick a range of at most {0} days").format(MAX_DAYS))
	rows = frappe.get_all(
		"Rental Billing Schedule",
		filters={
			"parenttype": "Rental Booking",
			"status": "Planned",
			"invoice_date": ["between", [start, end]],
		},
		fields=["parent", "invoice_date", "amount", "period_from", "period_to"],
		order_by="invoice_date asc, parent asc",
		limit=5000,
	)
	bookings = {
		b.name: b
		for b in frappe.get_all(
			"Rental Booking",
			filters={"name": ["in", list({r.parent for r in rows}) or [""]], "docstatus": 1},
			fields=["name", "customer", "currency"],
		)
	}
	days: dict = defaultdict(lambda: {"total": 0.0, "invoices": []})
	for r in rows:
		b = bookings.get(r.parent)
		if not b or (customer and b.customer != customer):
			continue
		day = days[str(r.invoice_date)]
		day["total"] = flt(day["total"] + flt(r.amount))
		day["invoices"].append(
			{
				"booking": b.name,
				"customer": b.customer,
				"amount": flt(r.amount),
				"currency": b.currency,
				"period_from": r.period_from,
				"period_to": r.period_to,
			}
		)
	out = [{"date": d, **v} for d, v in sorted(days.items())]
	return {"from": str(start), "to": str(end), "days": out, "total": flt(sum(d["total"] for d in out))}
