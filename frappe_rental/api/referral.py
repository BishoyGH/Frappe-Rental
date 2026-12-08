"""Referral endpoints (F083). Customers see their own code and results; the code is applied at sign-up."""

import frappe
from frappe import _

from frappe_rental.services.core import checkout, referrals


def _customer(customer: str | None = None) -> str:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to see your referral link"), frappe.PermissionError)
	mine = checkout.my_customers()
	if customer and frappe.has_permission(referrals.DOCTYPE, "read"):
		return customer
	if not mine or (customer and customer not in mine):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return customer or mine[0]


@frappe.whitelist(methods=["GET", "POST"])
def mine(customer: str | None = None) -> dict:
	return referrals.summary(_customer(customer))


@frappe.whitelist(methods=["POST"])
def apply_code(code: str, customer: str | None = None) -> dict:
	"""A new customer enters a friend's code before their first booking."""
	return {"referral": referrals.apply(code, _customer(customer))}
