"""Health API (F186, F218)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_roles
from frappe_rental.services.operations import health
from frappe_rental.services.setup import magic_link, two_factor

LIMIT = 60  # per IP per minute


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=LIMIT, seconds=60)
def check() -> dict:
	return health.status()


@frappe.whitelist(methods=["GET", "POST"])
def setup_issues() -> list[dict]:
	if not frappe.has_permission("Rental Settings", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return health.setup_issues()


@frappe.whitelist(methods=["GET", "POST"])
def two_factor_status() -> dict:
	require_roles("System Manager")
	return two_factor.status()


@frappe.whitelist(methods=["POST"])
def two_factor_enforce(enable: int = 1) -> dict:
	require_roles("System Manager")
	return two_factor.enforce(bool(int(enable)))


@frappe.whitelist(methods=["GET", "POST"])
def magic_link_status() -> dict:
	require_roles("System Manager")
	return magic_link.status()


@frappe.whitelist(methods=["POST"])
def magic_link_enable(enable: int = 1, expiry_minutes: int = 10) -> dict:
	require_roles("System Manager")
	return magic_link.enable(bool(int(enable)), int(expiry_minutes))
