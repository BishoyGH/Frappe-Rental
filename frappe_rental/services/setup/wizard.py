"""Guided setup by business type (F211).

Each business type bundles Rental Type presets with one sample item per type (rate card, item and, where a
unit needs no serial, asset or batch, a couple of units). ``plan`` lists what would be created and ``apply``
creates it. Everything is idempotent, so running the wizard twice creates nothing new.
"""

import frappe
from frappe import _
from frappe.utils import flt

from frappe_rental.services.core import rental_type
from frappe_rental.services.core.booking import TYPE_UNIT_TO_PRICING
from frappe_rental.services.setup.setup import create_defaults

# type -> (sample item, sample rate per time unit, unit names)
BUSINESS_TYPES = {
	"equipment": {
		"label": "Equipment and tools",
		"types": {
			"Device": ("Sample camera kit", 600, []),
			"Tool": ("Sample power drill", 150, []),
			"Event Gear": ("Sample party tent", 900, []),
		},
	},
	"property": {
		"label": "Apartments, rooms and spaces",
		"types": {
			"Apartment": ("Sample 2BR apartment", 15000, ["Apt 1A", "Apt 1B"]),
			"Hotel Room": ("Sample double room", 1200, ["Room 101", "Room 102"]),
			"Meeting Room": ("Sample meeting room", 250, ["Room A"]),
			"Storage Unit": ("Sample 10 sqm unit", 2000, ["Unit 1", "Unit 2"]),
		},
	},
	"vehicles": {
		"label": "Vehicles, bikes and boats",
		"types": {
			"Vehicle": ("Sample compact car", 900, []),
			"Bicycle": ("Sample city bike", 120, []),
			"Boat Charter": ("Sample day boat", 1500, ["Boat 1"]),
		},
	},
	"services": {
		"label": "Services and maintenance contracts",
		"types": {
			"Photographer": ("Sample photo session", 800, ["Studio"]),
			"Tour Guide": ("Sample city tour", 400, ["Guide 1"]),
			"Maintenance": ("Sample maintenance plan", 3000, []),
		},
	},
	"hotel": {
		"label": "Hotel and guest house",
		"types": {
			"Hotel Room": ("Sample double room", 1200, ["Room 101", "Room 102"]),
			"Meeting Room": ("Sample function room", 400, ["Hall 1"]),
		},
	},
	"cars": {
		"label": "Car rental",
		"types": {"Vehicle": ("Sample compact car", 900, [])},
	},
	"studio": {
		"label": "Photo and video studio",
		"types": {
			"Photographer": ("Sample studio session", 800, ["Studio A"]),
			"Device": ("Sample lighting kit", 300, []),
		},
	},
}
# What the template gallery (F215) shows: an icon, a plain "what you get" line and the wizard kind behind it.
GALLERY = {
	"hotel": {
		"icon": "🏨",
		"blurb": "Rooms rented by the night with check-in, housekeeping and a security deposit, plus a function room by the hour.",
	},
	"cars": {
		"icon": "🚗",
		"blurb": "Cars rented by the day with a contract, a deposit, fuel level at hand-over and damage checks on return.",
	},
	"equipment": {
		"icon": "🛠️",
		"blurb": "Cameras, tools and party gear rented by the day, tracked by serial number with a deposit.",
	},
	"studio": {
		"icon": "📷",
		"blurb": "A studio booked by the hour or session, with lighting gear as an extra and a simple deposit.",
	},
}
SAMPLE_PREFIX = "Sample"


def business_types() -> list[dict]:
	return [{"key": k, "label": _(v["label"]), "types": list(v["types"])} for k, v in BUSINESS_TYPES.items()]


def gallery() -> list[dict]:
	"""Ready-made starting points: hotel, car, equipment and studio (F215). Each is a wizard kind."""
	out = []
	for key, meta in GALLERY.items():
		b = BUSINESS_TYPES[key]
		out.append(
			{
				"key": key,
				"label": _(b["label"]),
				"icon": meta["icon"],
				"blurb": _(meta["blurb"]),
				"types": list(b["types"]),
				"items": [v[0] for v in b["types"].values()],
			}
		)
	return out


def _bundle(kind: str) -> dict:
	if kind not in BUSINESS_TYPES:
		frappe.throw(_("Unknown business type {0}").format(kind))
	return BUSINESS_TYPES[kind]["types"]


def plan(kind: str) -> list[dict]:
	"""What ``apply`` would create for ``kind`` (existing records are marked)."""
	out = []
	for type_name, (item, rate, units) in _bundle(kind).items():
		out.append(
			{
				"rental_type": type_name,
				"type_exists": bool(frappe.db.exists("Rental Type", type_name)),
				"item": item,
				"item_exists": bool(frappe.db.exists("Rental Item", {"item_name": item})),
				"rate": rate,
				"units": units,
			}
		)
	return out


def _company() -> str:
	company = frappe.db.get_single_value("Global Defaults", "default_company") or frappe.db.get_value(
		"Company", {}, "name"
	)
	if not company:
		frappe.throw(_("Create a company first"))
	return company


def apply(kind: str, location: str | None = None, sample: bool = True) -> dict:
	"""Install the types of ``kind`` and, with ``sample``, one sample item per type. Returns what was created."""
	bundle = _bundle(kind)
	create_defaults()
	created = {"types": rental_type.install_presets(), "items": [], "units": [], "rate_cards": []}
	if not sample:
		return created
	company = _company()
	currency = frappe.db.get_value("Company", company, "default_currency")
	location = location or _("Main location")
	if not frappe.db.exists("Rental Location", location):
		frappe.get_doc({"doctype": "Rental Location", "location_name": location, "company": company}).insert()
	for type_name, (item_name, rate, units) in bundle.items():
		type_doc = frappe.db.get_value(
			"Rental Type", type_name, ["time_unit", "identification_mode"], as_dict=True
		)
		if not type_doc:
			continue
		unit = TYPE_UNIT_TO_PRICING.get(type_doc.time_unit, type_doc.time_unit)
		card = f"{item_name} {unit}"
		if not frappe.db.exists("Rental Rate Card", card):
			frappe.get_doc(
				{
					"doctype": "Rental Rate Card",
					"card_name": card,
					"currency": currency,
					"rates": [{"time_unit": unit, "rate": flt(rate)}],
				}
			).insert()
			created["rate_cards"].append(card)
		item = frappe.db.get_value("Rental Item", {"item_name": item_name})
		if not item:
			item = (
				frappe.get_doc(
					{
						"doctype": "Rental Item",
						"item_name": item_name,
						"rental_type": type_name,
						"rate_card": card,
						"location": location,
					}
				)
				.insert()
				.name
			)
			created["items"].append(item)
		if type_doc.identification_mode != "None":
			continue  # serial, asset, batch and pooled units need real identifiers: added by hand
		for unit in units:
			if not frappe.db.exists("Rental Unit", {"unit_name": unit, "rental_item": item}):
				doc = frappe.get_doc(
					{"doctype": "Rental Unit", "unit_name": unit, "rental_item": item, "location": location}
				).insert()
				created["units"].append(doc.name)
	return created
