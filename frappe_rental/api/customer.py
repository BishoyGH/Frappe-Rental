"""Customer 360 endpoint (F099)."""

import frappe

from frappe_rental.services import customer360


@frappe.whitelist(methods=["GET", "POST"])
def overview(customer: str, limit: int = 20) -> dict:
	"""Staff: a customer's bookings, contracts, deposits, balance and recent events."""
	return customer360.overview(customer, limit)
