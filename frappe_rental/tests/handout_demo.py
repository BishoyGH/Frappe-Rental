"""Clean demo company for the PDF handouts (F308): Nile Rentals, a small Cairo business renting cameras, projectors and flats.

    bench --site handouts16.localhost execute frappe_rental.tests.handout_demo.setup

Run by ``scripts/handout-site.sh`` on a fresh site (no E2E fixtures), so screenshots show only the names used in the
handouts. Idempotent. Demo numbers only; nothing here is real.
"""

import frappe
from frappe.utils import add_days, getdate, now_datetime

COMPANY = "Nile Rentals"
LOCATION = "Nile Rentals, Cairo"
CARDS = {
	"Camera kit daily": ("Day", 600),
	"Projector daily": ("Day", 250),
	"Apartment monthly": ("Month", 16000),
}
ITEMS = (
	# name, preset type, rate card, units
	("Canon R6 camera kit", "Device", "Camera kit daily", ["CAM-01", "CAM-02", "CAM-03"]),
	("Epson projector", "Device", "Projector daily", ["PRJ-01", "PRJ-02"]),
	("2-bedroom apartment, Maadi", "Apartment", "Apartment monthly", ["Apt 4B", "Apt 5A"]),
)
CUSTOMERS = ("Sara Mahmoud", "Nile Studios", "Omar Khaled", "Mona Adel")
# customer, item, days from today (start), length in days, confirm?
BOOKINGS = (
	("Nile Studios", "Canon R6 camera kit", -6, 3, True),
	("Sara Mahmoud", "Epson projector", -1, 2, True),
	("Omar Khaled", "Canon R6 camera kit", 0, 2, True),
	("Mona Adel", "Epson projector", 3, 1, False),
	("Nile Studios", "Canon R6 camera kit", 5, 4, False),
)


def _company() -> str:
	if not frappe.db.exists("Company", {}):
		from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

		year = now_datetime().year
		setup_complete(
			{
				"currency": "EGP",
				"full_name": "Nadia Hassan",
				"company_name": COMPANY,
				"timezone": "Africa/Cairo",
				"company_abbr": "NR",
				"industry": "Services",
				"country": "Egypt",
				"fy_start_date": f"{year}-01-01",
				"fy_end_date": f"{year}-12-31",
				"language": "english",
				"company_tagline": "Rent it, return it",
				"email": "nadia@example.com",
				"password": "admin",
				"chart_of_accounts": "Standard",
			}
		)
		frappe.clear_cache()
	from frappe_rental.compat.erpnext import ensure_setup_complete

	return ensure_setup_complete()


def _book(customer: str, rtype: str, item: str, start: str, end: str, confirm: bool) -> str:
	"""One booking in the demo location: held when the type asks for a hold, confirmed when ``confirm``."""
	from frappe_rental.services import lifecycle

	doc = frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"customer": customer,
			"rental_type": rtype,
			"location": LOCATION,
			"from_datetime": start,
			"to_datetime": end,
			"lines": [{"rental_item": item}],
		}
	).insert()
	if frappe.db.get_value("Rental Type", rtype, "requires_hold"):
		lifecycle.place_hold(doc)
	if confirm:
		doc.submit()
	return doc.name


def setup() -> None:
	from frappe_rental.services import rental_type
	from frappe_rental.services.demo import _serial_no
	from frappe_rental.services.setup import create_defaults
	from frappe_rental.tests.utils import make_customer

	company = _company()
	create_defaults()
	rental_type.install_presets()
	currency = frappe.db.get_value("Company", company, "default_currency")
	if not frappe.db.exists("Rental Location", LOCATION):
		frappe.get_doc({"doctype": "Rental Location", "location_name": LOCATION, "company": company}).insert()
	for card, (unit, rate) in CARDS.items():
		if not frappe.db.exists("Rental Rate Card", card):
			frappe.get_doc(
				{
					"doctype": "Rental Rate Card",
					"card_name": card,
					"currency": currency,
					"rates": [{"time_unit": unit, "rate": rate}],
				}
			).insert()
	items = {}
	for name, rtype, card, units in ITEMS:
		item = frappe.db.get_value("Rental Item", {"item_name": name})
		if not item:
			item = (
				frappe.get_doc(
					{
						"doctype": "Rental Item",
						"item_name": name,
						"rental_type": rtype,
						"rate_card": card,
						"location": LOCATION,
						"is_published": 1,
					}
				)
				.insert()
				.name
			)
		serial = frappe.db.get_value("Rental Type", rtype, "identification_mode") == "Serial"
		for unit in units:
			if not frappe.db.exists("Rental Unit", {"unit_name": unit, "rental_item": item}):
				frappe.get_doc(
					{
						"doctype": "Rental Unit",
						"unit_name": unit,
						"rental_item": item,
						"location": LOCATION,
						"serial_no": _serial_no(f"NR-{unit}") if serial else None,
					}
				).insert()
		items[name] = (item, rtype)
	for customer in CUSTOMERS:
		make_customer(customer)
	frappe.db.commit()
	if not frappe.db.exists("Rental Booking", {"customer": CUSTOMERS[0]}):
		today = getdate()
		for customer, name, offset, days, confirm in BOOKINGS:
			item, rtype = items[name]
			start = add_days(today, offset)
			_book(customer, rtype, item, f"{start} 10:00", f"{add_days(start, days)} 10:00", confirm)
			frappe.db.commit()
	frappe.db.commit()
