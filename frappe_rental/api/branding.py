"""Branding settings of the staff app and booking pages (F088)."""

import frappe

from frappe_rental.permissions import require_admin, require_signed_in
from frappe_rental.services.setup import branding


@frappe.whitelist(methods=["GET", "POST"])
def get_brand() -> dict:
	require_signed_in()
	return branding.get()


@frappe.whitelist(methods=["POST"])
def save_brand(name: str | None = None, logo: str | None = None, color: str | None = None) -> dict:
	require_admin()
	return branding.save(name, logo, color)
