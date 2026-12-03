"""Turnover-day restrictions (F009): arrivals and departures only on set weekdays.

A Rental Type lists the allowed weekdays as ``Mon,Tue,...`` (empty = any day). The check uses the booking's
local dates, so a Saturday arrival means Saturday where the unit is.
"""

import frappe
from frappe import _

from frappe_rental.services import pricing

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


def validate_booking(doc, rtype) -> None:
	arrival, departure = parse(rtype.get("arrival_days")), parse(rtype.get("departure_days"))
	if not (arrival or departure):
		return
	start, end = pricing.local_range({"from_datetime": doc.from_datetime, "to_datetime": doc.to_datetime})
	if arrival and DAYS[start.weekday()] not in arrival:
		frappe.throw(
			_("{0} bookings can only start on: {1}").format(
				doc.rental_type, ", ".join(d for d in DAYS if d in arrival)
			)
		)
	if departure and DAYS[end.weekday()] not in departure:
		frappe.throw(
			_("{0} bookings can only end on: {1}").format(
				doc.rental_type, ", ".join(d for d in DAYS if d in departure)
			)
		)
