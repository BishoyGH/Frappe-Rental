"""Branding settings of the staff app and booking pages (F088)."""

import frappe

from frappe_rental.services import branding


@frappe.whitelist(methods=["GET", "POST"])
def get_brand() -> dict:
	return branding.get()


@frappe.whitelist(methods=["POST"])
def save_brand(name: str | None = None, logo: str | None = None, color: str | None = None) -> dict:
	return branding.save(name, logo, color)
