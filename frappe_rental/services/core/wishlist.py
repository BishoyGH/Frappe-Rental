"""Wishlist and compare (F073): a signed-in customer saves published items and compares them side by side.

The list lives in the user's own defaults as JSON, like staff favourites. Only published items can be saved,
and compare shows only public facts.
"""

import json

import frappe

from frappe_rental.services.core import public_site

KEY = "rental_wishlist"
MAX_ITEMS = 50
MAX_COMPARE = 4


def get() -> list[str]:
	try:
		stored = json.loads(frappe.db.get_default(KEY, parent=frappe.session.user) or "[]")
	except ValueError:
		return []
	return [s for s in stored if isinstance(s, str)] if isinstance(stored, list) else []


def _save(items: list[str]) -> list[str]:
	frappe.defaults.set_user_default(KEY, json.dumps(items[:MAX_ITEMS]), user=frappe.session.user)
	return items[:MAX_ITEMS]


def toggle(item: str) -> dict:
	items = get()
	if item in items:
		items.remove(item)
		saved = False
	else:
		public_site._published(item)  # unpublished or unknown items look the same: not found
		items.append(item)
		saved = True
	return {"saved": saved, "items": _save(items)}


def compare(items: list[str] | None = None) -> list[dict]:
	names = (items or get())[:MAX_COMPARE]
	out = []
	for name in names:
		row = public_site._published(name)
		out.append(
			{
				"name": row.name,
				"item_name": row.item_name,
				"rental_type": row.rental_type,
				"location": row.get("location"),
			}
		)
	return out
