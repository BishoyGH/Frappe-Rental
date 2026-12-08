"""Customer credit endpoints (F043, F028, F027, F083). Staff see any customer; a signed-in customer sees their own."""

import frappe
from frappe import _

from frappe_rental.services.core import credit


def _allowed(customer: str | None) -> str:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to see your credit"), frappe.PermissionError)
	if customer and frappe.has_permission(credit.DOCTYPE, "read"):
		return customer
	from frappe_rental.services.core import checkout

	mine = checkout.my_customers()
	if not mine or (customer and customer not in mine):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return customer or mine[0]


@frappe.whitelist(methods=["GET", "POST"])
def balance(customer: str | None = None) -> dict:
	customer = _allowed(customer)
	return {"customer": customer, "balance": credit.balance(customer)}


@frappe.whitelist(methods=["GET", "POST"])
def statement(customer: str | None = None, limit: int = 50) -> dict:
	return credit.statement(_allowed(customer), limit)


@frappe.whitelist(methods=["POST"])
def add_credit(customer: str, amount: float, note: str | None = None) -> dict:
	"""Staff: give a customer credit (goodwill, refund kept as credit)."""
	if not frappe.has_permission(credit.DOCTYPE, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if float(amount) <= 0:
		frappe.throw(_("Amount must be greater than zero"))
	credit.add(customer, float(amount), "Manual", note=note)
	return {"customer": customer, "balance": credit.balance(customer)}
