"""Journal export endpoints (F143) for the staff Accounting export page."""

import frappe
from frappe import _

from frappe_rental.services.billing import accounting_export


def _roles_ok():
	if not frappe.has_permission("Sales Invoice", "read") or not frappe.has_permission("GL Entry", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def preview(from_date: str | None = None, to_date: str | None = None, company: str | None = None) -> dict:
	_roles_ok()
	default_from, default_to = accounting_export.default_period()
	return accounting_export.summary(from_date or default_from, to_date or default_to, company)


@frappe.whitelist(methods=["GET", "POST"])
def download(from_date: str, to_date: str, format: str = "generic", company: str | None = None) -> str:
	"""The journal as CSV text."""
	_roles_ok()
	return accounting_export.export_csv(from_date, to_date, format, company)
