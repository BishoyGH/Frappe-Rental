"""Rental fields on the native Location: timezone check and cost centre creation.

Stock leaves a Warehouse and the unit is deployed to a Location (see the decisions page), so rental
needs no Location DocType of its own. Company, timezone and cost centre are Custom Fields on Location.
"""

import zoneinfo

import frappe
from frappe import _


def validate_timezone(tz: str | None) -> None:
	if tz and tz not in zoneinfo.available_timezones():
		frappe.throw(_("Unknown timezone: {0}").format(tz))


def validate(doc, method=None) -> None:
	validate_timezone(doc.get("rental_timezone"))


def after_insert(doc, method=None) -> None:
	ensure_cost_center(doc)


def ensure_cost_center(location) -> str | None:
	"""Create a Cost Center named after the location under the company's root cost center. Idempotent."""
	if location.get("rental_cost_center"):
		return location.rental_cost_center
	company = location.get("rental_company")
	if not company:
		return None
	abbr = frappe.get_cached_value("Company", company, "abbr")
	name = f"{location.location_name} - {abbr}"
	if not frappe.db.exists("Cost Center", name):
		parent = frappe.db.get_value(
			"Cost Center",
			{"company": company, "is_group": 1, "parent_cost_center": ["is", "not set"]},
			"name",
		)
		if not parent:
			return None
		frappe.get_doc(
			{
				"doctype": "Cost Center",
				"cost_center_name": location.location_name,
				"company": company,
				"parent_cost_center": parent,
				"is_group": 0,
			}
		).insert(ignore_permissions=True)  # system-created accounting record, see test_location
	location.db_set("rental_cost_center", name)
	return name
