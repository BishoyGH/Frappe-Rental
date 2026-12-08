"""Per-user staff preferences and favourites (F106, F107), kept in the user's own defaults as one JSON value."""

import json

import frappe
from frappe import _

KEY = "rental_preferences"
CHOICES = {
	"date_format": {"dd-mm-yyyy", "mm-dd-yyyy", "yyyy-mm-dd"},
	"theme": {"light", "dark", "auto"},
	"calendar_view": {"day", "week", "month"},
	"extra_calendar": {"Default", "None", "Hijri", "Coptic", "Both"},
	"numerals": {"Default", "Western", "Arabic-Indic"},
}
FREE_TEXT = ("timezone", "default_location")
MAX_FAVOURITES = 30
MAX_RECENT = 10
DEFAULTS = {"favourites": [], "recent": []}


def get(user: str | None = None) -> dict:
	user = user or frappe.session.user
	try:
		stored = json.loads(frappe.db.get_default(KEY, parent=user) or "{}")
	except ValueError:
		stored = {}
	return {**DEFAULTS, **stored} if isinstance(stored, dict) else dict(DEFAULTS)


def _clean_links(values, limit) -> list[dict]:
	out = []
	for v in values or []:
		if not isinstance(v, dict) or not v.get("doctype") or not v.get("name"):
			frappe.throw(_("Each item needs a doctype and a name"))
		if not str(v["doctype"]).startswith("Rental "):
			frappe.throw(_("Only Rental documents can be pinned"))
		out.append({"doctype": str(v["doctype"]), "name": str(v["name"])[:140]})
	return list({(o["doctype"], o["name"]): o for o in out}.values())[:limit]


def save(changes: dict) -> dict:
	if not isinstance(changes, dict):
		frappe.throw(_("Preferences must be an object"))
	prefs = get()
	for key, value in changes.items():
		if key in CHOICES:
			if value not in CHOICES[key]:
				frappe.throw(_("{0} is not a valid choice for {1}").format(value, key))
			prefs[key] = value
		elif key in FREE_TEXT:
			prefs[key] = str(value or "")[:140]
		elif key == "favourites":
			prefs[key] = _clean_links(value, MAX_FAVOURITES)
		elif key == "recent":
			prefs[key] = _clean_links(value, MAX_RECENT)
		else:
			frappe.throw(_("Unknown preference {0}").format(key))
	frappe.defaults.set_user_default(KEY, json.dumps(prefs), user=frappe.session.user)
	return prefs


def toggle_favourite(doctype: str, name: str) -> dict:
	prefs = get()
	item = {"doctype": doctype, "name": name}
	items = [i for i in prefs["favourites"] if i != item]
	if len(items) == len(prefs["favourites"]):
		items.append(item)
	return save({"favourites": items})
