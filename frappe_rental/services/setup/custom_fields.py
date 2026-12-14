"""Custom fields this app adds to ERPNext doctypes (T16). Created on install and migrate; idempotent."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def _link(fieldname, label, options, insert_after, **kw):
	return {
		"fieldname": fieldname,
		"label": label,
		"fieldtype": "Link",
		"options": options,
		"insert_after": insert_after,
		"read_only": 1,
		"no_copy": 1,
		"module": "Rental",
		**kw,
	}


def _line_fields(after):
	return [
		_link("rental_unit", "Rental Unit", "Rental Unit", after, allow_on_submit=1),
		{
			"fieldname": "rental_order_line",
			"label": "Rental Order Line",
			"fieldtype": "Data",
			"insert_after": "rental_unit",
			"read_only": 1,
			"no_copy": 1,
			"hidden": 1,
			"module": "Rental",
		},
	]


CUSTOM_FIELDS = {
	"Location": [
		{
			"fieldname": "rental_section",
			"label": "Rental",
			"fieldtype": "Section Break",
			"insert_after": "is_group",
			"collapsible": 1,
			"module": "Rental",
		},
		{
			"fieldname": "rental_company",
			"label": "Company",
			"fieldtype": "Link",
			"options": "Company",
			"insert_after": "rental_section",
			"module": "Rental",
		},
		{
			"fieldname": "rental_timezone",
			"label": "Timezone",
			"fieldtype": "Data",
			"insert_after": "rental_company",
			"description": "Dates are stored in UTC and shown in this timezone.",
			"module": "Rental",
		},
		{
			"fieldname": "rental_cost_center",
			"label": "Cost Center",
			"fieldtype": "Link",
			"options": "Cost Center",
			"insert_after": "rental_timezone",
			"module": "Rental",
		},
	],
	"Issue": [
		_link("rental_order", "Rental Order", "Rental Order", "customer", in_standard_filter=1),
		_link("rental_unit", "Rental Unit", "Rental Unit", "rental_order"),
		{
			"fieldname": "rental_photo",
			"label": "Photo",
			"fieldtype": "Data",
			"insert_after": "rental_unit",
			"read_only": 1,
			"no_copy": 1,
			"module": "Rental",
		},
	],
	"Webhook": [
		{
			"fieldname": "rental_events",
			"label": "Rental events",
			"fieldtype": "Small Text",
			"insert_after": "webhook_docevent",
			"depends_on": "eval:doc.webhook_doctype=='Rental Event Log'",
			"description": "Comma separated rental event names. Empty means every event. Used for Rental Event Log webhooks.",
			"module": "Rental",
		}
	],
	"Sales Invoice": [
		_link("rental_order", "Rental Order", "Rental Order", "customer_name", in_standard_filter=1),
		{
			"fieldname": "rental_billing_key",
			"label": "Rental Billing Key",
			"fieldtype": "Data",
			"insert_after": "rental_order",
			"read_only": 1,
			"no_copy": 1,
			"hidden": 1,
			"search_index": 1,
			"module": "Rental",
			"description": "Order and schedule rows this invoice bills; a second run finds it and creates nothing",
		},
	],
	"Sales Invoice Item": [
		*_line_fields("item_name"),
		_link("rental_order", "Rental Order", "Rental Order", "rental_order_line"),
	],
	"Customer": [
		{
			"fieldname": "rental_preferences",
			"label": "Rental Preferences",
			"description": "Copied to new orders, e.g. accessible room, quiet floor",
			"fieldtype": "Small Text",
			"insert_after": "customer_group",
			"module": "Rental",
		},
		{
			"fieldname": "rental_notify_language",
			"label": "Message Language",
			"description": "Overrides the template language for this customer, e.g. ar or en",
			"fieldtype": "Data",
			"insert_after": "customer_group",
			"module": "Rental",
		},
		{
			"fieldname": "rental_muted_events",
			"label": "Muted Notifications",
			"description": "Event names (one per line) this customer does not want messages for",
			"fieldtype": "Small Text",
			"insert_after": "rental_notify_language",
			"module": "Rental",
		},
		{
			"fieldname": "rental_marketing_consent",
			"label": "Agreed to Marketing",
			"fieldtype": "Check",
			"insert_after": "rental_muted_events",
			"read_only": 1,
			"module": "Rental",
		},
		{
			"fieldname": "rental_terms_version",
			"label": "Accepted Terms Version",
			"fieldtype": "Data",
			"insert_after": "rental_marketing_consent",
			"read_only": 1,
			"module": "Rental",
		},
		{
			"fieldname": "rental_consent_on",
			"label": "Consent Recorded On",
			"fieldtype": "Datetime",
			"insert_after": "rental_terms_version",
			"read_only": 1,
			"module": "Rental",
		},
	],
	"Journal Entry": [_link("rental_deposit", "Rental Deposit", "Rental Deposit", "voucher_type")],
	"Serial No": [
		_link("rental_order", "Rented On", "Rental Order", "warehouse"),
		_link("rental_customer", "Rented To", "Customer", "rental_order"),
	],
	"Asset": [
		_link("rental_unit", "Rental Unit", "Rental Unit", "item_name"),
		_link("rental_customer", "Rented to", "Customer", "rental_unit"),
		_link("rental_order", "Rental Order", "Rental Order", "rental_customer"),
	],
	"Item": [
		{
			"fieldname": "rental_section",
			"label": "Rental",
			"fieldtype": "Section Break",
			"insert_after": "item_name",
			"collapsible": 0,
			"module": "Rental",
		},
		{
			"fieldname": "rental_type",
			"label": "Rental Type",
			"fieldtype": "Link",
			"options": "Rental Type",
			"insert_after": "rental_section",
			"in_standard_filter": 1,
			"module": "Rental",
			"description": "Set this to offer the item for rent. Its Rental Type decides how it is booked, priced and handed over.",
		},
		{
			"fieldname": "rental_location",
			"label": "Rental Location",
			"fieldtype": "Link",
			"options": "Location",
			"insert_after": "rental_type",
			"depends_on": "rental_type",
			"module": "Rental",
		},
		{
			"fieldname": "rate_card",
			"label": "Rate Card",
			"fieldtype": "Link",
			"options": "Rental Rate Card",
			"insert_after": "rental_location",
			"depends_on": "rental_type",
			"module": "Rental",
		},
		{
			"fieldname": "capacity_people",
			"label": "Capacity (people)",
			"fieldtype": "Int",
			"insert_after": "rate_card",
			"depends_on": "rental_type",
			"module": "Rental",
		},
		{
			"fieldname": "rental_spare_part",
			"label": "Rental spare part or consumable",
			"fieldtype": "Check",
			"insert_after": "capacity_people",
			"module": "Rental",
			"description": "Shown on the Spare parts page; used on maintenance tasks and visits",
		},
		{
			"fieldname": "rental_details_section",
			"label": "Rental details",
			"fieldtype": "Section Break",
			"insert_after": "rental_spare_part",
			"collapsible": 1,
			"depends_on": "rental_type",
			"module": "Rental",
		},
		{
			"fieldname": "rental_images",
			"label": "Images and media",
			"fieldtype": "Table",
			"options": "Rental Item Image",
			"insert_after": "rental_details_section",
			"module": "Rental",
		},
		{
			"fieldname": "rental_amenities",
			"label": "Amenities",
			"fieldtype": "Table",
			"options": "Rental Item Amenity",
			"insert_after": "rental_images",
			"module": "Rental",
		},
		{
			"fieldname": "rental_attributes",
			"label": "Attributes",
			"fieldtype": "Table",
			"options": "Rental Attribute Value",
			"insert_after": "rental_amenities",
			"module": "Rental",
		},
		{
			"fieldname": "rental_translations",
			"label": "Translations",
			"fieldtype": "Table",
			"options": "Rental Item Translation",
			"insert_after": "rental_attributes",
			"module": "Rental",
		},
	],
	"Task": [
		_link("rental_order", "Rental Order", "Rental Order", "project", in_standard_filter=1),
		_link("rental_unit", "Rental Unit", "Rental Unit", "rental_order"),
		{
			"fieldname": "visit_kind",
			"label": "Visit Kind",
			"fieldtype": "Select",
			"options": "\nVisit\nRepair\nCleaning\nShift\nInspection",
			"insert_after": "rental_unit",
			"in_standard_filter": 1,
			"module": "Rental",
		},
	],
	"Timesheet": [_link("rental_order", "Rental Order", "Rental Order", "customer", in_standard_filter=1)],
	"Project": [
		_link("rental_order", "Rental Order", "Rental Order", "customer", search_index=1),
	],
}


STAMP = "rental_custom_fields_hash"


def _digest() -> str:
	import hashlib
	import json

	return hashlib.sha1(json.dumps(CUSTOM_FIELDS, sort_keys=True, default=str).encode()).hexdigest()


def is_current() -> bool:
	"""True when the fields in CUSTOM_FIELDS were already installed and the definitions have not changed."""
	if frappe.db.get_default(STAMP) != _digest():
		return False
	return all(
		frappe.db.exists("Custom Field", {"dt": dt, "fieldname": fields[0]["fieldname"]})
		for dt, fields in CUSTOM_FIELDS.items()
		if fields
	)


def install(only_if_changed: bool = False) -> None:
	"""Create or update the custom fields. ``only_if_changed`` skips the work when nothing changed (migrate)."""
	if only_if_changed and is_current():
		return
	_install()
	frappe.db.set_default(STAMP, _digest())


def _install() -> None:
	try:
		create_custom_fields(CUSTOM_FIELDS, update=True)
	except frappe.ValidationError:
		# Frappe v16 on Postgres re-validates a standard field whose JSON `link_filters` the driver
		# returns already decoded, and rejects it. Remove when Frappe fixes it. Retry per doctype
		# without the re-validation, then rebuild the tables (covered by the Postgres CI legs).
		frappe.db.rollback()
		for doctype, fields in CUSTOM_FIELDS.items():
			for f in fields:
				name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": f["fieldname"]})
				doc = frappe.get_doc({"doctype": "Custom Field", "dt": doctype, **f})
				if name:
					doc.name = name
					doc.flags.in_import = True
					doc.db_update()
				else:
					doc.flags.in_import = True
					doc.set_new_name()
					doc.db_insert()
			frappe.clear_cache(doctype=doctype)
			frappe.db.updatedb(doctype)
