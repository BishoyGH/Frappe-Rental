"""Wishlist and compare endpoints (F073). Signed-in users only."""

import frappe
from frappe import _

from frappe_rental.services import wishlist


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to save items"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def mine() -> list[str]:
	_signed_in()
	return wishlist.get()


@frappe.whitelist(methods=["POST"])
def toggle(item: str) -> dict:
	_signed_in()
	return wishlist.toggle(item)


@frappe.whitelist(methods=["GET", "POST"])
def compare(items: str | list | None = None) -> list[dict]:
	_signed_in()
	return wishlist.compare(frappe.parse_json(items) if isinstance(items, str) else items)
