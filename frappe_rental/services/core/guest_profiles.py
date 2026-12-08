"""Saved guest profiles and companions (F071): people a signed-in customer books for, kept in their own defaults."""

import json

import frappe
from frappe import _

KEY = "rental_companions"
MAX_PEOPLE = 20
FIELDS = ("full_name", "relation", "id_number", "phone")


def get() -> list[dict]:
	try:
		rows = json.loads(frappe.db.get_default(KEY, parent=frappe.session.user) or "[]")
	except ValueError:
		return []
	return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def save(people: list[dict]) -> list[dict]:
	if not isinstance(people, list):
		frappe.throw(_("People must be a list"))
	clean = []
	for p in people[:MAX_PEOPLE]:
		if not isinstance(p, dict) or not str(p.get("full_name") or "").strip():
			frappe.throw(_("Each person needs a name"))
		clean.append({f: str(p.get(f) or "").strip()[:140] for f in FIELDS})
	frappe.defaults.set_user_default(KEY, json.dumps(clean), user=frappe.session.user)
	return clean
