"""Nile Rentals sample data for the screenshots in the tutorials (docs only, not used by tests).

    bench --site demo16.localhost execute frappe_rental.tests.docs_data.seed

Idempotent. The same names appear in the manual (website/src/content/docs/manual).
"""

import frappe
from frappe.utils import add_days, get_datetime, today

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core.booking_views import create_booking
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests.utils import make_customer

ITEMS = [  # name, type, day rate, unit names
	("Canon R6 camera kit", "Camera", 600, ["CAM-01", "CAM-02", "CAM-03"]),
	("Epson projector", "Projector", 250, ["PRJ-01", "PRJ-02"]),
]
CUSTOMERS = ["Sara Mahmoud", "Nile Studios", "Omar Khaled", "Mona Adel"]


def seed() -> None:
	company = ensure_setup_complete()
	create_defaults()
	cur = frappe.db.get_value("Company", company, "default_currency")
	for name, type_name, rate, units in ITEMS:
		if not frappe.db.exists("Rental Type", type_name):
			frappe.get_doc(
				{"doctype": "Rental Type", "type_name": type_name, "mode": "Resource", "time_unit": "Day"}
			).insert()
		card = f"{name} day"
		if not frappe.db.exists("Rental Rate Card", card):
			frappe.get_doc(
				{
					"doctype": "Rental Rate Card",
					"card_name": card,
					"currency": cur,
					"rates": [{"time_unit": "Day", "rate": rate}],
				}
			).insert()
		if not frappe.db.exists("Rental Item", {"item_name": name}):
			item = frappe.get_doc(
				{"doctype": "Rental Item", "item_name": name, "rental_type": type_name, "rate_card": card}
			).insert()
			for u in units:
				frappe.get_doc({"doctype": "Rental Unit", "unit_name": u, "rental_item": item.name}).insert()
	for c in CUSTOMERS:
		make_customer(c)
	if not frappe.db.exists("Rental Booking", {"customer": "Omar Khaled"}):
		item = frappe.db.get_value("Rental Item", {"item_name": ITEMS[0][0]})
		for cust, start, days in (("Omar Khaled", 0, 2), ("Sara Mahmoud", 3, 3), ("Nile Studios", 7, 4)):
			create_booking(
				{
					"customer": cust,
					"rental_type": ITEMS[0][1],
					"from_datetime": get_datetime(f"{add_days(today(), start)} 10:00:00"),
					"to_datetime": get_datetime(f"{add_days(today(), start + days)} 10:00:00"),
					"lines": [{"rental_item": item, "qty": 1}],
				}
			)
	frappe.db.commit()
