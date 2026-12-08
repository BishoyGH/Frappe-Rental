"""Dashboard API (T30): KPI cards for the staff app. Figures come from services.reports."""

import frappe
from frappe import _

from frappe_rental.services.operations import dashboards, reports


@frappe.whitelist(methods=["GET", "POST"])
def kpis(company: str | None = None) -> dict:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if company and not frappe.has_permission("Company", "read", company):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return reports.kpis(company)


@frappe.whitelist(methods=["GET", "POST"])
def revenue(
	from_date: str, to_date: str, group_by: str = "rental_type", company: str | None = None
) -> list[dict]:
	if not frappe.has_permission("Sales Invoice", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return reports.revenue(from_date, to_date, company, group_by)


@frappe.whitelist(methods=["GET", "POST"])
def today(location: str | None = None) -> dict:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if location and not frappe.has_permission("Rental Location", "read", location):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return reports.today_board(location=location)


@frappe.whitelist(methods=["GET", "POST"])
def layout() -> dict:
	"""The tiles to show on the Dashboard for the current user (F138)."""
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return dashboards.get_layout()


@frappe.whitelist(methods=["POST"])
def save_layout(tiles: str | list, scope: str = "User", role: str | None = None) -> dict:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return dashboards.save_layout(tiles, scope, role)


@frappe.whitelist(methods=["POST"])
def reset_layout(scope: str = "User", role: str | None = None) -> dict:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return dashboards.reset_layout(scope, role)
