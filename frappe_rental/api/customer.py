"""Customer 360 endpoint (F099)."""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.contracts import consent
from frappe_rental.services.core import customer360, customer_settings
from frappe_rental.services.setup import gdpr


@frappe.whitelist(methods=["GET", "POST"])
def overview(customer: str, limit: int = 20) -> dict:
	"""Staff: a customer's bookings, contracts, deposits, balance and recent events."""
	require_signed_in()
	return customer360.overview(customer, limit)


@frappe.whitelist(methods=["POST"])
def record_consent(customer: str, marketing: int | None = None, terms_version: str | None = None) -> dict:
	"""Staff: record a customer's marketing consent and accepted terms version (F179)."""
	if not frappe.has_permission("Customer", "write", customer):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return consent.record(customer, None if marketing is None else bool(int(marketing)), terms_version)


@frappe.whitelist(methods=["GET", "POST"])
def get_settings(customer: str) -> dict:
	"""Staff: the customer's invoice batching and message language (F049)."""
	require_signed_in()
	return customer_settings.get(customer)


@frappe.whitelist(methods=["POST"])
def save_settings(
	customer: str, invoice_batch: str | None = None, notify_language: str | None = None
) -> dict:
	"""Staff: set invoice batching (Weekly, Monthly or empty) and the message language."""
	require_signed_in()
	return customer_settings.save(customer, invoice_batch, notify_language)


@frappe.whitelist(methods=["GET", "POST"])
def export_data(customer: str) -> dict:
	"""Manager: everything the app holds about a customer (F172)."""
	require_signed_in()
	return gdpr.export(customer)


@frappe.whitelist(methods=["POST"])
def erase_data(customer: str) -> dict:
	"""Manager: anonymise a customer and remove contacts and ID documents (F172)."""
	require_signed_in()
	return gdpr.erase(customer)
