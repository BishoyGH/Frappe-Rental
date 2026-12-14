"""Turnover-day restrictions (F009): arrivals and departures only on set weekdays.

A Rental Type lists the allowed weekdays as ``Mon,Tue,...`` (empty = any day). The check uses the booking's
local dates, so a Saturday arrival means Saturday where the unit is.
"""

import frappe
from frappe import _
from frappe.utils import cint, getdate

from frappe_rental.services.core import pricing

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def parse(value: str | None) -> set[str]:
	days = {d.strip().title()[:3] for d in (value or "").replace(";", ",").split(",") if d.strip()}
	unknown = days - set(DAYS)
	if unknown:
		frappe.throw(
			_("Unknown weekday {0}. Use Mon, Tue, Wed, Thu, Fri, Sat, Sun").format(", ".join(sorted(unknown)))
		)
	return days


def validate_type(rtype) -> None:
	parse(rtype.get("arrival_days"))
	parse(rtype.get("departure_days"))
	for row in rtype.get("stay_rules") or []:
		if cint(row.min_days) < 0 or cint(row.max_days) < 0:
			frappe.throw(_("Stay rule days cannot be negative"))
		if cint(row.max_days) and cint(row.min_days) > cint(row.max_days):
			frappe.throw(_("Stay rule minimum cannot exceed its maximum"))
		if row.from_date and row.to_date and getdate(row.from_date) > getdate(row.to_date):
			frappe.throw(_("Stay rule season ends before it starts"))


def limits_for(rtype, arrival) -> tuple[int, int]:
	"""(min_days, max_days) for an arrival date: the strictest of every matching Stay Rule row (0 = none)."""
	arrival = getdate(arrival)
	low, high = 0, 0
	for row in rtype.get("stay_rules") or []:
		if row.from_date and arrival < getdate(row.from_date):
			continue
		if row.to_date and arrival > getdate(row.to_date):
			continue
		if row.arrival_day and row.arrival_day != DAYS[arrival.weekday()]:
			continue
		low = max(low, cint(row.min_days))
		if cint(row.max_days):
			high = min(high, cint(row.max_days)) if high else cint(row.max_days)
	return low, high


def validate_stay_length(doc, rtype) -> None:
	if not (rtype.get("stay_rules") or []):
		return
	start, end = pricing.local_range({"from_datetime": doc.start_datetime, "to_datetime": doc.end_datetime})
	days = (end.date() - start.date()).days
	low, high = limits_for(rtype, start.date())
	if low and days < low:
		frappe.throw(
			_("{0} orders starting {1} need at least {2} days").format(doc.rental_type, start.date(), low)
		)
	if high and days > high:
		frappe.throw(
			_("{0} orders starting {1} allow at most {2} days").format(doc.rental_type, start.date(), high)
		)


def validate_order(doc, rtype) -> None:
	"""Fixed-term orders only: an open-ended order has no end day to check."""
	if not doc.end_datetime:
		return
	validate_stay_length(doc, rtype)
	arrival, departure = parse(rtype.get("arrival_days")), parse(rtype.get("departure_days"))
	if not (arrival or departure):
		return
	start, end = pricing.local_range({"from_datetime": doc.start_datetime, "to_datetime": doc.end_datetime})
	if arrival and DAYS[start.weekday()] not in arrival:
		frappe.throw(
			_("{0} orders can only start on: {1}").format(
				doc.rental_type, ", ".join(d for d in DAYS if d in arrival)
			)
		)
	if departure and DAYS[end.weekday()] not in departure:
		frappe.throw(
			_("{0} orders can only end on: {1}").format(
				doc.rental_type, ", ".join(d for d in DAYS if d in departure)
			)
		)
