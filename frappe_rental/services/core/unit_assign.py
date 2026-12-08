"""Auto-assign the best free unit (F016).

``rank`` orders the free units of an item for a window by a strategy:

- ``least_waste``: the unit whose idle gap before and after the window is smallest, so bookings pack tightly
  and long free stretches stay open for long bookings.
- ``preferred_location``: units at the given location first, then by name.
- ``least_used``: the unit with the fewest booked hours, which spreads wear evenly.

Ties fall back to the unit name, so the result is stable. ``best`` returns the first unit or None.
"""

from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import get_datetime

from frappe_rental.services.core import availability

STRATEGIES = ("least_waste", "preferred_location", "least_used")
LOOKAROUND_DAYS = 30


def rank(
	rental_item: str,
	start,
	end,
	strategy: str = "least_waste",
	location: str | None = None,
	rental_type: str | None = None,
) -> list[str]:
	if strategy not in STRATEGIES:
		frappe.throw(_("Unknown strategy {0}").format(strategy))
	free = availability.free_units(rental_item, start, end, 1, rental_type)
	start, end = get_datetime(start), get_datetime(end)
	if strategy == "preferred_location":
		places = dict(
			frappe.get_all("Rental Unit", {"name": ["in", free]}, ["name", "location"], as_list=True)
		)
		return sorted(free, key=lambda u: (places.get(u) != location, u))
	if strategy == "least_used":
		return sorted(free, key=lambda u: (_booked_hours(u, start), u))
	return sorted(free, key=lambda u: (_idle_gap(u, start, end), u))


def best(rental_item: str, start, end, strategy: str = "least_waste", **kw) -> str | None:
	ranked = rank(rental_item, start, end, strategy, **kw)
	return ranked[0] if ranked else None


def _rows(unit, start, end):
	return availability.overlapping_rows(unit, start, end)


def _idle_gap(unit, start, end) -> float:
	"""Hours between the window and the nearest neighbouring bookings, capped at the look-around."""
	span = timedelta(days=LOOKAROUND_DAYS)
	rows = _rows(unit, start - span, end + span)
	before = [
		get_datetime(r["busy_to"]) for r in rows if r["busy_to"] and get_datetime(r["busy_to"]) <= start
	]
	after = [get_datetime(r["busy_from"]) for r in rows if get_datetime(r["busy_from"]) >= end]
	gap_before = (start - max(before)) if before else span
	gap_after = (min(after) - end) if after else span
	return (gap_before + gap_after).total_seconds() / 3600


def _booked_hours(unit, start) -> float:
	span = timedelta(days=LOOKAROUND_DAYS)
	total = 0.0
	for r in _rows(unit, start - span, start + span):
		if r["busy_to"]:
			total += (get_datetime(r["busy_to"]) - get_datetime(r["busy_from"])).total_seconds() / 3600
	return total
