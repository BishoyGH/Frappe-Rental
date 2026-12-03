"""Customer 360 endpoint (F099)."""

import frappe
from frappe import _

from frappe_rental.services import consent, customer360


@frappe.whitelist(methods=["GET", "POST"])
def overview(customer: str, limit: int = 20) -> dict:
	"""Staff: a customer's bookings, contracts, deposits, balance and recent events."""
	return customer360.overview(customer, limit)


@frappe.whitelist(methods=["POST"])
def record_consent(customer: str, marketing: int | None = None, terms_version: str | None = None) -> dict:
	"""Staff: record a customer's marketing consent and accepted terms version (F179)."""
	if not frappe.has_permission("Customer", "write", customer):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return consent.record(customer, None if marketing is None else bool(int(marketing)), terms_version)
