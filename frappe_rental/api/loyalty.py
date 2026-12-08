"""Loyalty endpoints (F027): a customer sees and redeems their own points; staff can adjust."""

import frappe
from frappe import _

from frappe_rental.services.core import checkout, loyalty


def _customer(customer: str | None) -> str:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to see your points"), frappe.PermissionError)
	if customer and frappe.has_permission(loyalty.DOCTYPE, "read"):
		return customer
	mine = checkout.my_customers()
	if not mine or (customer and customer not in mine):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return customer or mine[0]


@frappe.whitelist(methods=["GET", "POST"])
def balance(customer: str | None = None) -> dict:
	customer = _customer(customer)
	cfg = loyalty.settings()
	points = loyalty.balance(customer)
	return {
		"customer": customer,
		"points": points,
		"worth": round(points * cfg.value, 2),
		"enabled": bool(cfg.enabled),
	}


@frappe.whitelist(methods=["POST"])
def redeem_points(points: int, customer: str | None = None) -> dict:
	return loyalty.redeem(_customer(customer), int(points))


@frappe.whitelist(methods=["POST"])
def adjust_points(customer: str, points: int, note: str | None = None) -> dict:
	"""Staff: add or remove points by hand."""
	if not frappe.has_permission(loyalty.DOCTYPE, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	loyalty.add(customer, int(points), "Adjusted", note=note)
	return {"customer": customer, "points": loyalty.balance(customer)}
