"""Issues reported by customers during a rental (F086)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.operations import issues


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to report an issue"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def report_issue(name: str, description: str, photo: str | None = None) -> dict:
	require_signed_in()
	_signed_in()
	return issues.report(name, description, photo)


@frappe.whitelist(methods=["GET", "POST"])
def my_issues(name: str) -> list[dict]:
	require_signed_in()
	_signed_in()
	return issues.mine(name)


@frappe.whitelist(methods=["GET", "POST"])
def issue_list(status: str = "Open") -> list[dict]:
	if status not in ("Open", "Resolved") or not frappe.has_permission(issues.DOCTYPE, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return issues.listing(status)


@frappe.whitelist(methods=["POST"])
def resolve_issue(name: str, resolution: str | None = None) -> dict:
	if not frappe.has_permission(issues.DOCTYPE, "write", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"status": issues.resolve(name, resolution)}
