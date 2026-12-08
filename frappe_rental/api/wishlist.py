"""Wishlist and compare endpoints (F073). Signed-in users only."""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in, require_staff
from frappe_rental.services.core import wishlist


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to save items"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def mine() -> list[str]:
	require_signed_in()
	_signed_in()
	return wishlist.get()


@frappe.whitelist(methods=["POST"])
def toggle(item: str) -> dict:
	require_staff()
	_signed_in()
	return wishlist.toggle(item)


@frappe.whitelist(methods=["GET", "POST"])
def compare(items: str | list | None = None) -> list[dict]:
	require_staff()
	_signed_in()
	return wishlist.compare(frappe.parse_json(items) if isinstance(items, str) else items)


@frappe.whitelist(methods=["GET", "POST"])
def companions() -> list[dict]:
	"""Saved guest profiles and companions (F071)."""
	require_staff()
	_signed_in()
	from frappe_rental.services.core import guest_profiles

	return guest_profiles.get()


@frappe.whitelist(methods=["POST"])
def save_companions(people: str | list) -> list[dict]:
	require_staff()
	_signed_in()
	from frappe_rental.services.core import guest_profiles

	return guest_profiles.save(frappe.parse_json(people) if isinstance(people, str) else people)
