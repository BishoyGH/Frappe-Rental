"""Health API (F186, F218)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.services import health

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
