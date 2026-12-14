"""Sample data (R081): the six starter setups with rate cards, items, units, a customer and one order.

``bench --site <site> execute frappe_rental.services.setup.sample_data.seed_demo`` fills a fresh site so the first
booking takes minutes. Everything is created only when missing, so running it twice changes nothing.
Needs a Company (made by the ERPNext setup wizard).
"""

import frappe
from frappe import _
from frappe.utils import add_days, get_datetime, nowdate

from frappe_rental.services.setup import starters

# starter file -> (rate card name, rates, item name, how many units, extra card values)
KITS = {
	"hall": ("Hall rates", [{"time_unit": "Hour", "rate": 400}], "Main hall", 1, {}),
	"car": (
		"Car rates",
		[{"time_unit": "Day", "rate": 900}],
		"Compact car",
		3,
		{"overage_tiers": [{"from_qty": 0, "rate": 3}]},
	),
	"tool-pool": ("Tool rates", [{"time_unit": "Week", "rate": 250}], "Rotary hammer drill", 4, {}),
	"copier": (
		"Copier rates",
		[{"time_unit": "Month", "rate": 600}],
		"Office copier",
		2,
		{
			"kind_prices": [
				{"kind": "Black and White", "rate": 600, "overage_rate": 0.1},
				{"kind": "Colour", "rate": 1200, "overage_rate": 0.6},
			]
		},
	),
	"guard-post": ("Guard rates", [{"time_unit": "Hour", "rate": 80}], "Night guard", 2, {}),
	"cleaning-site": ("Cleaning rates", [{"time_unit": "Day", "rate": 500}], "Office cleaning round", 1, {}),
}


def _company() -> str:
	company = frappe.db.get_single_value("Rental Settings", "default_company") or frappe.db.get_value(
		"Company", {}, "name"
	)
	if not company:
		frappe.throw(_("Create a Company first (ERPNext setup wizard)"))
	return company


def _card(name: str, rates: list, company: str, extra: dict) -> str:
	if not frappe.db.exists("Rental Rate Card", name):
		currency = frappe.db.get_value("Company", company, "default_currency")
		frappe.get_doc(
			{"doctype": "Rental Rate Card", "card_name": name, "currency": currency, "rates": rates, **extra}
		).insert()
	return name


def _identity(item: str, rtype: str, unit_name: str) -> dict:
	"""What a unit of this type must point at: a Serial No (machines, cars), an Employee (guards)."""
	mode = frappe.db.get_value("Rental Type", rtype, "identification_mode")
	if mode == "Serial":
		code = frappe.db.get_value("Rental Item", item, "item_code")
		serial = f"SN-{unit_name}".replace(" ", "-").upper()
		if not frappe.db.exists("Serial No", serial):
			frappe.get_doc(
				{"doctype": "Serial No", "serial_no": serial, "item_code": code, "company": _company()}
			).insert()
		return {"serial_no": serial}
	if mode == "Pooled":
		return {"quantity_available": 4}
	if mode == "Person":
		return {"employee": _employee(unit_name)}
	return {}


def _employee(name: str) -> str:
	found = frappe.db.get_value("Employee", {"employee_name": name})
	if found:
		return found
	if not frappe.db.exists("Gender", "Other"):
		frappe.get_doc({"doctype": "Gender", "gender": "Other"}).insert()
	return (
		frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": name,
				"company": _company(),
				"gender": "Other",
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2020-01-01",
				"status": "Active",
			}
		)
		.insert()
		.name
	)


def _item(name: str, rtype: str, card: str, units: int) -> str:
	item = frappe.db.get_value("Rental Item", {"item_name": name})
	if not item:
		item = (
			frappe.get_doc(
				{"doctype": "Rental Item", "item_name": name, "rental_type": rtype, "rate_card": card}
			)
			.insert()
			.name
		)
	pooled = frappe.db.get_value("Rental Type", rtype, "identification_mode") == "Pooled"
	for n in range(1, 2 if pooled else units + 1):
		unit_name = f"{name} {n:02d}"
		if not frappe.db.exists("Rental Unit", {"unit_name": unit_name}):
			frappe.get_doc(
				{
					"doctype": "Rental Unit",
					"unit_name": unit_name,
					"rental_item": item,
					**_identity(item, rtype, unit_name),
				}
			).insert()
	return item


def seed_demo() -> dict:
	"""Create the sample catalogue, a customer and a draft hall booking. Returns what exists."""
	company = _company()
	made = {"types": [], "items": []}
	for starter, (card_name, rates, item_name, units, extra) in KITS.items():
		made["types"] += starters.import_starter(starter)
		rtype = starters._read(starter)["rental_types"][0]["type_name"]
		card = _card(card_name, rates, company, extra)
		made["items"].append(_item(item_name, rtype, card, units))
	customer = "Sample Customer"
	if not frappe.db.exists("Customer", customer):
		frappe.get_doc(
			{"doctype": "Customer", "customer_name": customer, "customer_type": "Company"}
		).insert()
	made["customer"] = customer
	if not frappe.db.exists("Rental Order", {"customer": customer, "rental_type": "Hall"}):
		start = get_datetime(f"{add_days(nowdate(), 7)} 18:00:00")
		order = frappe.get_doc(
			{
				"doctype": "Rental Order",
				"customer": customer,
				"rental_type": "Hall",
				"company": company,
				"start_datetime": start,
				"end_datetime": get_datetime(f"{add_days(nowdate(), 7)} 22:00:00"),
				"lines": [{"rental_item": made["items"][0]}],
			}
		).insert()
		made["order"] = order.name
	frappe.db.commit()  # noqa: command entry point
	return made
