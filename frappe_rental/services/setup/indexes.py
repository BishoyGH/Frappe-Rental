"""Composite indexes for the hot queries (T55). Applied on migrate by each doctype's `on_doctype_update`.

`frappe.db.add_index` is public on v15 and v16 (MariaDB and Postgres) and does nothing when the index
exists, so migrate is idempotent. Single-column indexes stay as `search_index` in the doctype JSON.
"""

import frappe

INDEXES = {
	# availability: overlapping_rows filters unit + window; release() deletes by source
	"Rental Availability Cache": [
		["rental_unit", "busy_from", "busy_to"],
		["source_doctype", "source_name"],
	],
	# free_units: the units of one item that are not out of service
	"Rental Unit": [["rental_item", "status"]],
	# invoicing job: Planned rows due by date
	"Rental Order Schedule": [["status", "invoice_date"], ["parent", "status"]],
	# pending events per booking, leftovers by date, idempotency by source
	"Rental Billable Event": [
		["rental_order", "status"],
		["status", "event_date"],
		["source_doctype", "source_name", "event_type"],
	],
	# calendars, lists, reports
	"Rental Order": [["start_datetime", "end_datetime"], ["customer", "status"], ["status"]],
	"Rental Order Line": [["rental_unit", "parent"]],
}


def apply(doctype: str) -> None:
	for fields in INDEXES.get(doctype, []):
		frappe.db.add_index(doctype, fields)
