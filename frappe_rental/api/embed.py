"""Booking widget settings and the code to paste on a website (F079)."""

import frappe
from frappe import _

from frappe_rental.permissions import require_admin
from frappe_rental.services.core import embed


@frappe.whitelist(methods=["GET", "POST"])
def get(item: str | None = None) -> dict:
	if not frappe.has_permission("Rental Settings", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {**embed.snippet(item), "can_edit": bool(frappe.has_permission("Rental Settings", "write"))}


@frappe.whitelist(methods=["POST"])
def save_origins(origins: str = "") -> dict:
	require_admin()
	return embed.save_origins(origins)
