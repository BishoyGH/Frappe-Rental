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
			"fieldname": "rental_booking_line",
			"label": "Rental Booking Line",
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
		_link("rental_booking", "Rental Booking", "Rental Booking", "customer", in_standard_filter=1),
		_link("rental_unit", "Rental Unit", "Rental Unit", "rental_booking"),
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
	"Sales Order": [
		_link("rental_booking", "Rental Booking", "Rental Booking", "customer_name", in_standard_filter=1)
	],
	"Sales Invoice": [
		_link("rental_booking", "Rental Booking", "Rental Booking", "customer_name", in_standard_filter=1),
		{
			"fieldname": "rental_payer_group",
			"label": "Rental Payer Group",
			"fieldtype": "Data",
			"insert_after": "rental_booking",
			"read_only": 1,
			"no_copy": 0,
			"search_index": 1,
			"module": "Rental",
			"description": "First invoice of a split-billed booking (F047)",
		},
		{
			"fieldname": "rental_payer_share",
			"label": "Rental Payer Share %",
			"fieldtype": "Percent",
			"insert_after": "rental_payer_group",
			"read_only": 1,
			"no_copy": 0,
			"module": "Rental",
		},
		{
			"fieldname": "rental_billing_row",
			"label": "Rental Billing Row",
			"fieldtype": "Data",
			"insert_after": "rental_booking",
			"read_only": 1,
			"no_copy": 1,
			"hidden": 1,
			"search_index": 1,
			"module": "Rental",
		},
	],
	"Sales Order Item": _line_fields("item_name"),
	"Sales Invoice Item": [
		*_line_fields("item_name"),
		# T50: consolidated invoices reference the booking and billing row per item
		_link("rental_booking", "Rental Booking", "Rental Booking", "rental_booking_line"),
		{
			"fieldname": "rental_billing_row",
			"label": "Rental Billing Row",
			"fieldtype": "Data",
			"insert_after": "rental_booking",
			"read_only": 1,
			"no_copy": 1,
			"hidden": 1,
			"search_index": 1,
			"module": "Rental",
		},
	],
	"Customer": [
		{
			"fieldname": "rental_consolidate_invoices",
			"label": "Consolidate Rental Invoices",
			"description": "One invoice per billing run for all of this customer's rentals",
			"fieldtype": "Check",
			"insert_after": "customer_group",
			"module": "Rental",
		},
		{
			"fieldname": "rental_invoice_batch",
			"label": "Rental Invoice Batching",
			"description": "Hold due rental invoices and send them together on this schedule",
			"fieldtype": "Select",
			"options": "\nWeekly\nMonthly",
			"insert_after": "rental_consolidate_invoices",
			"module": "Rental",
		},
		{
			"fieldname": "rental_preferences",
			"label": "Rental Preferences",
			"description": "Copied to new bookings, e.g. accessible room, quiet floor",
			"fieldtype": "Small Text",
			"insert_after": "rental_consolidate_invoices",
			"module": "Rental",
		},
		{
			"fieldname": "rental_notify_language",
			"label": "Message Language",
			"description": "Overrides the template language for this customer, e.g. ar or en",
			"fieldtype": "Data",
			"insert_after": "rental_consolidate_invoices",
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
		_link("rental_booking", "Rented On", "Rental Booking", "warehouse"),
		_link("rental_customer", "Rented To", "Customer", "rental_booking"),
	],
	"Stock Entry": [_link("rental_handover", "Rental Handover", "Rental Handover", "stock_entry_type")],
	"Asset Movement": [_link("rental_handover", "Rental Handover", "Rental Handover", "purpose")],
	"Asset": [
		_link("rental_unit", "Rental Unit", "Rental Unit", "item_name"),
		_link("rental_customer", "Rented to", "Customer", "rental_unit"),
		_link("rental_contract", "Rental Contract", "Rental Contract", "rental_customer"),
	],
	"Item": [
		_link("rental_item", "Rental Item", "Rental Item", "item_name"),
		{
			"fieldname": "rental_type",
			"label": "Rental Type",
			"fieldtype": "Link",
			"options": "Rental Type",
			"insert_after": "rental_item",
			"in_standard_filter": 1,
			"module": "Rental",
			"description": "Set this to offer the item for rent. Its Rental Type decides how it is booked, priced and handed over.",
		},
		{
			"fieldname": "rental_spare_part",
			"label": "Rental spare part or consumable",
			"fieldtype": "Check",
			"insert_after": "rental_type",
			"module": "Rental",
			"description": "Shown on the Spare parts page; used on maintenance tasks and visits",
		},
	],
	"Project": [
		_link("rental_booking", "Rental Booking", "Rental Booking", "customer", search_index=1),
		_link("rental_contract", "Rental Contract", "Rental Contract", "rental_booking", search_index=1),
	],
	"Timesheet": [
		{
			"fieldname": "rental_approval",
			"label": "Rental Approval",
			"fieldtype": "Select",
			"options": "\nPending\nApproved\nRejected",
			"insert_after": "note",
			"read_only": 1,
			"no_copy": 1,
			"search_index": 1,
			"module": "Rental",
		},
		{
			"fieldname": "rental_reject_reason",
			"label": "Rental Reject Reason",
			"fieldtype": "Data",
			"insert_after": "rental_approval",
			"read_only": 1,
			"no_copy": 1,
			"module": "Rental",
		},
		{
			"fieldname": "rental_billed",
			"label": "Rental Hours Processed",
			"fieldtype": "Check",
			"insert_after": "rental_reject_reason",
			"read_only": 1,
			"no_copy": 1,
			"module": "Rental",
		},
		{
			"fieldname": "rental_hours_drawn",
			"label": "Rental Hours Drawn From Allocation",
			"fieldtype": "Float",
			"insert_after": "rental_billed",
			"read_only": 1,
			"no_copy": 1,
			"module": "Rental",
		},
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
