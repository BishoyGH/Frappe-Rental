"""Waitlist and substitutes (R053): ask for something fully booked and be told when it frees up.

`check` runs when an order stops holding units (cancelled, completed, hold expired) and daily. Every waiting
entry that can now be served is marked Notified and fires `waitlist_available` once. `substitutes` answers
"what else can we offer": other free units of the item, then free items of the same Rental Type.
"""

import frappe
from frappe import _
from frappe.utils import flt, get_datetime, now_datetime

from frappe_rental.services.core import availability
from frappe_rental.services.operations import events

DOCTYPE = "Rental Waitlist Entry"


def validate(doc) -> None:
	availability.validate_range(doc.from_datetime, doc.to_datetime)
	if flt(doc.qty) <= 0:
		doc.qty = 1
	if (
		doc.rental_unit
		and frappe.db.get_value("Rental Unit", doc.rental_unit, "rental_item") != doc.rental_item
	):
		frappe.throw(_("Unit {0} does not belong to {1}").format(doc.rental_unit, doc.rental_item))


def add(
	customer, rental_item, from_datetime, to_datetime, qty: float = 1, rental_unit=None, notes=None
) -> str:
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"customer": customer,
			"rental_item": rental_item,
			"rental_unit": rental_unit,
			"from_datetime": from_datetime,
			"to_datetime": to_datetime,
			"qty": qty or 1,
			"notes": notes,
		}
	)
	doc.insert()
	return doc.name


def can_serve(entry) -> bool:
	rental_type = frappe.db.get_value("Rental Item", entry.rental_item, "rental_type")
	if entry.rental_unit:
		return availability.is_available(
			entry.rental_unit, entry.from_datetime, entry.to_datetime, entry.qty, rental_type
		)
	return bool(
		availability.free_units(
			entry.rental_item, entry.from_datetime, entry.to_datetime, entry.qty, rental_type
		)
	)


def check(rental_items: list[str] | None = None, now=None) -> list[str]:
	"""Notify every waiting entry that can be served now. Idempotent: an entry is notified once."""
	filters = {"status": "Waiting", "to_datetime": [">", now or now_datetime()]}
	if rental_items is not None:
		if not rental_items:
			return []
		filters["rental_item"] = ["in", list(set(rental_items))]
	notified = []
	for name in frappe.get_all(DOCTYPE, filters=filters, pluck="name", order_by="creation asc"):
		entry = frappe.get_doc(DOCTYPE, name)
		if not can_serve(entry):
			continue
		entry.db_set({"status": "Notified", "notified_on": now_datetime()})
		events.emit("waitlist_available", entry)
		notified.append(name)
	return notified


def on_release(order) -> list[str]:
	"""After an order frees its units."""
	return check([row.rental_item for row in order.lines if row.rental_item])


def expire(now=None) -> int:
	"""Daily: entries whose period has started can no longer be served."""
	names = frappe.get_all(
		DOCTYPE,
		filters={"status": ["in", ["Waiting", "Notified"]], "from_datetime": ["<", now or now_datetime()]},
		pluck="name",
	)
	for name in names:
		frappe.db.set_value(DOCTYPE, name, "status", "Cancelled")
	return len(names)


def daily() -> None:
	expire()
	check()


def substitutes(rental_item: str, from_datetime, to_datetime, qty: float = 1, limit: int = 5) -> dict:
	availability.validate_range(from_datetime, to_datetime)
	start, end = get_datetime(from_datetime), get_datetime(to_datetime)
	rental_type = frappe.db.get_value("Rental Item", rental_item, "rental_type")
	units = availability.free_units(rental_item, start, end, qty, rental_type)[:limit]
	items = []
	if rental_type:
		for item in frappe.get_all(
			"Rental Item",
			filters={"rental_type": rental_type, "name": ["!=", rental_item]},
			fields=["name", "item_name"],
			order_by="item_name asc",
		):
			free = availability.free_units(item.name, start, end, qty, rental_type)
			if free:
				items.append({"rental_item": item.name, "item_name": item.item_name, "rental_unit": free[0]})
			if len(items) >= limit:
				break
	return {"units": units, "items": items}
