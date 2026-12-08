"""Print layout endpoints (F102): preview a booking, handover or contract in its layout."""

import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.setup import print_layouts


@frappe.whitelist(methods=["GET", "POST"])
def preview(doctype: str, name: str, print_format: str | None = None) -> dict:
	"""The document rendered in its Rental Type's layout (or the bundled one), plus a PDF link."""
	require_staff()
	if doctype not in print_layouts.KINDS or not isinstance(name, str) or not name:
		frappe.throw(_("This document has no rental print layout"))
	if print_format and not frappe.db.exists("Print Format", {"name": print_format, "doc_type": doctype}):
		frappe.throw(_("Unknown print format"))
	return print_layouts.render(doctype, name, print_format)


@frappe.whitelist(methods=["GET", "POST"])
def layouts(doctype: str) -> list[str]:
	"""Print Formats that can be chosen for ``doctype``."""
	if doctype not in print_layouts.KINDS:
		frappe.throw(_("This document has no rental print layout"))
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_all("Print Format", filters={"doc_type": doctype, "disabled": 0}, pluck="name")
