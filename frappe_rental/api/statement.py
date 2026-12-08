"""Statement of account endpoints (F039)."""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.billing import billing_calendar, statement


@frappe.whitelist(methods=["GET", "POST"])
def get(customer: str, as_of: str | None = None) -> dict:
	"""Staff: a customer's open rental invoices and ageing."""
	statement.check_permission(customer)
	return statement.statement(customer, as_of)


@frappe.whitelist(methods=["GET", "POST"])
def mine() -> list[dict]:
	"""Portal: statements for the customers the signed-in user acts for."""
	require_signed_in()
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to see your statement"), frappe.PermissionError)
	return statement.mine()


@frappe.whitelist(methods=["GET", "POST"])
def upcoming(from_date: str | None = None, to_date: str | None = None, customer: str | None = None) -> dict:
	"""Staff: planned invoices by date with day totals (F048)."""
	billing_calendar.check_permission()
	return billing_calendar.calendar(from_date, to_date, customer)
