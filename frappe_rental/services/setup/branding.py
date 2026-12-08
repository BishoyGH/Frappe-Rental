"""White-label branding: name, logo and accent colour (F088).

The values live in Rental Settings and travel to the staff app and the booking pages in the boot data, so no
extra request is needed. The colour is checked as a hex value (#rgb or #rrggbb) because it ends up in a CSS
variable. An empty name falls back to "Rental"; an empty colour leaves the default look.
"""

import re

import frappe
from frappe import _

FIELDS = ("brand_name", "brand_logo", "brand_color")
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
DEFAULT_NAME = "Rental"


def get() -> dict:
	values = {f: frappe.db.get_single_value("Rental Settings", f) for f in FIELDS}
	return {
		"name": values["brand_name"] or DEFAULT_NAME,
		"logo": values["brand_logo"] or None,
		"color": values["brand_color"] if HEX.match(values["brand_color"] or "") else None,
	}


def save(name: str | None = None, logo: str | None = None, color: str | None = None) -> dict:
	if not frappe.has_permission("Rental Settings", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	name, color, logo = (name or "").strip(), (color or "").strip(), (logo or "").strip()
	if len(name) > 60:
		frappe.throw(_("The brand name is at most 60 characters"))
	if color and not HEX.match(color):
		frappe.throw(_("Use a colour like #2563eb"))
	if logo and not logo.startswith(("/files/", "/private/files/", "https://")):
		frappe.throw(_("The logo must be an uploaded file or an https link"))
	doc = frappe.get_doc("Rental Settings")
	doc.update({"brand_name": name or None, "brand_logo": logo or None, "brand_color": color or None})
	doc.save()
	return get()
