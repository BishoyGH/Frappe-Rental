"""Help articles and search (F216) for signed-in staff."""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.setup import help_center


def _signed_in():
	if frappe.session.user == "Guest":
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def search(q: str = "") -> list[dict]:
	require_signed_in()
	_signed_in()
	return help_center.search(q)


@frappe.whitelist(methods=["GET", "POST"])
def article(slug: str) -> dict:
	require_signed_in()
	_signed_in()
	return help_center.article(slug)
