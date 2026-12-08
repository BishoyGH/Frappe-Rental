"""Overbooking mode (F007): accept pooled bookings above stock, then list and resolve the excess.

A Rental Type may set ``overbook_percent``. For pooled units ``availability.is_available`` then allows that
much more than ``quantity_available`` (10 units at 20% accept 12). ``report`` finds the pooled units whose
booked load goes above the real quantity in a window and, for each booking involved, suggests other units of the
same item that are free for its period at honest capacity. Nothing is moved automatically: staff pick.
"""

import frappe
from frappe.utils import add_days, flt, get_datetime, now_datetime

from frappe_rental.services.core import availability

MAX_UNITS = 100


def report(days: int = 30, start=None) -> list[dict]:
	start = get_datetime(start or now_datetime())
	end = get_datetime(add_days(start, max(1, min(int(days), 365))))
	types = frappe.get_all("Rental Type", filters={"overbook_percent": [">", 0]}, pluck="name")
	if not types:
		return []
	items = frappe.get_all("Rental Item", filters={"rental_type": ["in", types]}, pluck="name")
	units = frappe.get_all(
		"Rental Unit",
		filters={"rental_item": ["in", items or [""]], "identification_mode": "Pooled"},
		fields=["name", "rental_item", "quantity_available"],
		limit=MAX_UNITS,
	)
	out = []
	for unit in units:
		rows = availability.overlapping_rows(unit.name, start, end, None, False)
		peak = availability.peak_load(rows, start, end)
		if peak <= flt(unit.quantity_available):
			continue
		bookings = []
		for row in sorted(rows, key=lambda r: str(r["busy_from"])):
			if row.get("source_doctype") != "Rental Booking":
				continue
			source = ("Rental Booking", row["source_name"])
			bookings.append(
				{
					"booking": row["source_name"],
					"from": str(row["busy_from"]),
					"to": str(row["busy_to"]) if row["busy_to"] else None,
					"qty": flt(row["qty"]),
					"alternatives": [
						u
						for u in availability.free_units(
							unit.rental_item,
							row["busy_from"],
							row["busy_to"],
							flt(row["qty"]),
							None,
							source,
							overbook=False,
						)
						if u != unit.name
					][:5],
				}
			)
		out.append(
			{
				"unit": unit.name,
				"item": unit.rental_item,
				"quantity": flt(unit.quantity_available),
				"peak": peak,
				"excess": flt(peak - flt(unit.quantity_available)),
				"bookings": bookings,
			}
		)
	return out
