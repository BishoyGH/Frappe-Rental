"""Technician mobile view API (F158). Reads what the user may see; completing reuses the housekeeping and contract APIs."""

import frappe
from frappe import _

from frappe_rental.services.operations import technician


@frappe.whitelist(methods=["GET", "POST"])
def my_jobs() -> dict:
	if frappe.session.user == "Guest" or not frappe.has_permission("Rental Housekeeping Task", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return technician.my_jobs(frappe.session.user)
