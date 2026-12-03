"""Staff preferences and favourites (F106, F107). Each user manages only their own."""

import frappe
from frappe import _

from frappe_rental.services import user_prefs


def _staff() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def get_preferences() -> dict:
	_staff()
	return user_prefs.get()


@frappe.whitelist(methods=["POST"])
def save_preferences(changes: str | dict) -> dict:
	_staff()
	return user_prefs.save(frappe.parse_json(changes) if isinstance(changes, str) else changes)


@frappe.whitelist(methods=["POST"])
def toggle_favourite(doctype: str, name: str) -> dict:
	_staff()
	if not frappe.has_permission(doctype, "read", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return user_prefs.toggle_favourite(doctype, name)
