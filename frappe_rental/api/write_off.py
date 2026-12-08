"""Small-balance write-off endpoints (F052)."""

import frappe
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_staff
from frappe_rental.services.billing import write_off


@frappe.whitelist(methods=["GET", "POST"])
def candidates(max_amount: float | None = None, customer: str | None = None) -> list:
	require_staff()
	return write_off.candidates(max_amount, customer)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def write_off_invoices(invoices: str | list, max_amount: float | None = None) -> dict:
	require_staff()
	names = frappe.parse_json(invoices) if isinstance(invoices, str) else invoices
	return write_off.write_off(names, max_amount)
