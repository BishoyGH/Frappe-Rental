"""Global search for the staff app (F090): one box across bookings, customers, units and items.

Reads go through ``frappe.get_list`` so each user only finds what their own permissions allow.
When ``like`` finds fewer than the limit, the fuzzy index (F184) tops the list up with near matches, marked
``fuzzy``, so a typo or a different Arabic spelling still finds the record.
"""

import frappe
from frappe import _
from frappe.utils import cint

from frappe_rental.services.core import fuzzy_index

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
		fuzzy = {}
		if len(rows) < limit:
			found = {r.name for r in rows}
			wanted = [n for n in fuzzy_index.match(doctype, fields, query, limit * 3) if n not in found]
			if wanted:
				extra = frappe.get_list(
					doctype,
					fields=["name", title_field] if title_field != "name" else ["name"],
					filters={"name": ["in", wanted]},
					limit=len(wanted),
				)
				order = {n: i for i, n in enumerate(wanted)}
				extra.sort(key=lambda r: order[r.name])
				fuzzy = {r.name: r for r in extra[: limit - len(rows)]}
		for row in [*rows, *fuzzy.values()]:
			title = row.get(title_field) or row.name
			entry = {
				"type": _(label),
				"doctype": doctype,
				"name": row.name,
				"title": title,
				"route": route.format(name=row.name),
			}
			if row.name in fuzzy:
				entry["fuzzy"] = True
			results.append(entry)
	return results
