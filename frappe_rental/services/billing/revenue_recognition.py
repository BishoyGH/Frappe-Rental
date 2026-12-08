"""Revenue recognition schedule for prepaid long stays (F053).

A booking's net total is earned day by day over the stay, not on the day it is paid. ``schedule`` splits the net
total into calendar months in proportion to the days of the stay in each month (the last month takes the rounding
remainder, so the parts always add up). ``deferred_report`` says, as of a date, how much of the confirmed
bookings is already recognised and how much is still deferred. It is a report only; it posts nothing.
"""

import frappe
from frappe import _
from frappe.utils import add_days, flt, get_datetime, getdate, nowdate

SKIP = ("Draft", "Hold", "Cancelled", "No Show")


def _days(booking) -> list:
	start = getdate(get_datetime(booking.from_datetime))
	end = getdate(get_datetime(booking.to_datetime))
	if end <= start:
		return [start]
	out, day = [], start
	while day < end:  # the check-out day is not a night of the stay
		out.append(day)
		day = getdate(add_days(day, 1))
	return out


def schedule(name: str) -> dict:
	doc = frappe.get_doc("Rental Booking", name)
	if not frappe.has_permission("Rental Booking", "read", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	days = _days(doc)
	total = flt(doc.net_total, 2)
	per_month: dict[str, int] = {}
	for d in days:
		per_month[d.strftime("%Y-%m")] = per_month.get(d.strftime("%Y-%m"), 0) + 1
	months = sorted(per_month)
	rows, allocated = [], 0.0
	for i, m in enumerate(months):
		amount = (
			flt(total - allocated, 2) if i == len(months) - 1 else flt(total * per_month[m] / len(days), 2)
		)
		allocated = flt(allocated + amount, 2)
		rows.append({"month": m, "days": per_month[m], "amount": amount})
	return {"booking": doc.name, "net_total": total, "days": len(days), "months": rows}


def recognised_to(name: str, as_of=None) -> float:
	"""Part of the booking's net total earned up to and including ``as_of``."""
	doc = frappe.get_doc("Rental Booking", name)
	days = _days(doc)
	cutoff = getdate(as_of or nowdate())
	elapsed = len([d for d in days if d <= cutoff])
	if not days:
		return 0.0
	return flt(flt(doc.net_total) * elapsed / len(days), 2)


def deferred_report(as_of=None, min_days: int = 28) -> dict:
	"""Recognised and deferred amounts for confirmed bookings of at least ``min_days`` nights."""
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	cutoff = getdate(as_of or nowdate())
	rows = frappe.get_list(
		"Rental Booking",
		filters={"docstatus": 1, "status": ["not in", SKIP], "to_datetime": [">", cutoff]},
		fields=["name", "customer", "from_datetime", "to_datetime", "net_total", "currency"],
		limit_page_length=1000,
	)
	out, total_rec, total_def = [], 0.0, 0.0
	for r in rows:
		days = _days(frappe._dict(r))
		if len(days) < int(min_days or 0) or getdate(get_datetime(r.from_datetime)) > cutoff:
			continue
		rec = recognised_to(r.name, cutoff)
		deferred = flt(flt(r.net_total) - rec, 2)
		total_rec, total_def = total_rec + rec, total_def + deferred
		out.append(
			{
				"booking": r.name,
				"customer": r.customer,
				"net_total": flt(r.net_total, 2),
				"recognised": rec,
				"deferred": deferred,
				"nights": len(days),
			}
		)
	return {
		"as_of": str(cutoff),
		"recognised": flt(total_rec, 2),
		"deferred": flt(total_def, 2),
		"bookings": out,
	}
