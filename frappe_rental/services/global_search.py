"""Global search for the staff app (F090): one box across bookings, customers, units and items.

Reads go through ``frappe.get_list`` so each user only finds what their own permissions allow.
"""

import frappe
from frappe import _
from frappe.utils import cint

MIN_LENGTH = 2
MAX_PER_TYPE = 5
SOURCES = (
	# doctype, label, fields searched, field shown as the title, staff app route
	("Rental Booking", "Booking", ("name", "customer"), "name", "/bookings/{name}"),
	("Customer", "Customer", ("name", "customer_name"), "customer_name", "/customers/{name}"),
	("Rental Unit", "Unit", ("name", "unit_name", "barcode", "serial_no"), "unit_name", "/units/{name}"),
	("Rental Item", "Item", ("name", "item_name"), "item_name", "/items/{name}"),
)


def search(query: str, limit: int = MAX_PER_TYPE) -> list[dict]:
	query = (query or "").strip()
	if len(query) < MIN_LENGTH:
		return []
	limit = max(1, min(cint(limit) or MAX_PER_TYPE, 20))
	results = []
	for doctype, label, fields, title_field, route in SOURCES:
		if not frappe.has_permission(doctype, "read"):
			continue
		meta = frappe.get_meta(doctype)
		like = [[doctype, f, "like", f"%{query}%"] for f in fields if f == "name" or meta.has_field(f)]
		rows = frappe.get_list(
			doctype,
			fields=["name", title_field] if title_field != "name" else ["name"],
			or_filters=like,
			order_by="modified desc",
			limit_page_length=limit,
		)
		for row in rows:
			title = row.get(title_field) or row.name
			results.append(
				{
					"type": _(label),
					"doctype": doctype,
					"name": row.name,
					"title": title,
					"route": route.format(name=row.name),
				}
			)
	return results
