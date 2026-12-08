"""Overbooking report API (F007)."""

import frappe
from frappe import _

from frappe_rental.services.core import overbooking


@frappe.whitelist(methods=["GET", "POST"])
def overbooked(days: int = 30) -> list[dict]:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return overbooking.report(int(days))
