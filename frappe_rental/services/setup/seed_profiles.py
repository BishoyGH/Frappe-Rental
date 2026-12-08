"""Seed data profiles (F204): ready-made data sets for development, demos and load checks.

``small`` is the two-preset demo with one held booking. ``hotel`` installs the property sample items and a set of
guests with bookings spread over the coming weeks. ``equipment`` does the same for tools and gear. ``load``
builds one item with many units and ``count`` bookings (default 100000), committing in batches so a long run can
be stopped and repeated: bookings already made for a seed customer are skipped, so a second run only tops up.
Everything uses the normal services, so pricing and availability rules apply; nothing here bypasses validation.

Run with ``bench --site <site> rental-seed <profile> [--count N]``.
"""

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now_datetime

from frappe_rental.services.setup import demo, wizard

PROFILES = {
	"small": "Two presets, two customers and one held booking",
	"hotel": "Rooms, apartments and meeting rooms with guests and bookings",
	"equipment": "Tools and gear with customers and bookings",
	"load": "One item with many units and 100000 bookings (set --count)",
}
DEFAULT_COUNT = {"hotel": 30, "equipment": 30, "load": 100000}
LOCATION = "Seed Location"
BATCH = 250


def profiles() -> list[dict]:
	return [{"name": k, "description": _(v)} for k, v in PROFILES.items()]


def seed(profile: str, count: int | None = None) -> dict:
	if profile not in PROFILES:
		frappe.throw(_("Unknown profile {0}. Choose one of {1}").format(profile, ", ".join(PROFILES)))
	if profile == "small":
		out = demo.make_demo(with_bookings=True)
		return {"profile": profile, "customers": len(out["customers"]), "bookings": len(out["bookings"])}
	count = int(count if count is not None else DEFAULT_COUNT[profile])
	if count < 0:
		frappe.throw(_("The count cannot be negative"))
	if profile == "load":
		return _load(count)
	kind = "property" if profile == "hotel" else "equipment"
	made = wizard.apply(kind, location=LOCATION)
	items = [
		(rtype, item)
		for rtype, item in frappe.get_all(
			"Rental Item",
			filters={"location": LOCATION, "item_name": ["like", f"{wizard.SAMPLE_PREFIX}%"]},
			fields=["rental_type", "name"],
			as_list=True,
		)
	]
	bookings = _spread(items, count)
	return {"profile": profile, "items": len(made["items"]) or len(items), "bookings": bookings}


def _customer(i: int) -> str:
	from frappe_rental.tests.utils import make_customer

	return make_customer(f"Seed Customer {i:06d}")


def _commit() -> None:
	if not frappe.flags.in_test:  # tests roll back, and must not leave seed rows behind
		frappe.db.commit()


STAY_DAYS = {"Week": 7, "Month": 31, "Year": 366}


def _book(customer: str, rtype: str, item: str, start, days: int, unit: str | None = None) -> bool:
	if frappe.db.exists("Rental Booking", {"customer": customer}):
		return False
	line = {"rental_item": item}
	if unit:
		line["rental_unit"] = unit
	doc = frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"customer": customer,
			"rental_type": rtype,
			"location": LOCATION,
			"from_datetime": f"{start} 10:00:00",
			"to_datetime": f"{add_days(start, days)} 10:00:00",
			"lines": [line],
		}
	)
	frappe.db.savepoint("seed_booking")
	try:
		doc.insert()
	except frappe.ValidationError:
		# a type with rules the seed dates do not meet (minimum stay, arrival days): skip, never force
		frappe.db.rollback(save_point="seed_booking")
		return False
	return True


def _spread(items: list[tuple], count: int) -> int:
	"""``count`` bookings, one per customer, walking through the sample items and weeks ahead."""
	if not items:
		return 0
	made, today = 0, getdate(now_datetime())
	for i in range(count):
		rtype, item = items[i % len(items)]
		start = add_days(today, 7 + (i // len(items)) * 3)
		unit = frappe.db.get_value("Rental Type", rtype, "time_unit")
		made += _book(_customer(i), rtype, item, start, STAY_DAYS.get(unit, 2))
	_commit()
	return made


def _load(count: int) -> dict:
	demo.make_demo()
	if not frappe.db.exists("Rental Location", LOCATION):
		frappe.get_doc(
			{
				"doctype": "Rental Location",
				"location_name": LOCATION,
				"company": frappe.db.get_value("Rental Location", demo.LOCATION, "company"),
			}
		).insert()
	item = frappe.db.get_value("Rental Item", {"item_name": next(iter(demo.ITEMS))})
	units = max(1, count // 50)
	have = set(frappe.get_all("Rental Unit", filters={"rental_item": item}, pluck="unit_name"))
	unit_names = []
	for n in range(units):
		name = f"SEED-{n:05d}"
		unit_names.append(name)
		if name not in have:
			frappe.get_doc(
				{
					"doctype": "Rental Unit",
					"unit_name": name,
					"rental_item": item,
					"location": LOCATION,
					"serial_no": demo._serial_no(f"SEED-{name}"),
				}
			).insert()
		if n % BATCH == BATCH - 1:
			_commit()
	_commit()
	ids = dict(
		frappe.get_all(
			"Rental Unit", filters={"rental_item": item}, fields=["unit_name", "name"], as_list=True
		)
	)
	today, made = getdate(now_datetime()), 0
	for i in range(count):
		unit = ids[unit_names[i % units]]
		start = add_days(today, 7 + (i // units) * 3)
		made += _book(_customer(i), "Device", item, start, 2, unit)
		if i % BATCH == BATCH - 1:
			_commit()
	_commit()
	return {"profile": "load", "units": units, "bookings": made}
