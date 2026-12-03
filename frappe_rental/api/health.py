"""Health API (F186, F218)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.services import health, magic_link, two_factor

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
	if "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return two_factor.status()


@frappe.whitelist(methods=["POST"])
def two_factor_enforce(enable: int = 1) -> dict:
	if "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return two_factor.enforce(bool(int(enable)))


@frappe.whitelist(methods=["GET", "POST"])
def magic_link_status() -> dict:
	if "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return magic_link.status()


@frappe.whitelist(methods=["POST"])
def magic_link_enable(enable: int = 1, expiry_minutes: int = 10) -> dict:
	if "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return magic_link.enable(bool(int(enable)), int(expiry_minutes))
