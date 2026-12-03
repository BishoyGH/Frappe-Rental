"""Staff review of customers' self check-ins (F069)."""

import frappe
from frappe import _

from frappe_rental.services import self_checkin


@frappe.whitelist(methods=["POST"])
def decide(check_in: str, approved: bool, note: str | None = None) -> dict:
	if not frappe.has_permission(self_checkin.DOCTYPE, "write", check_in):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"status": self_checkin.verify(check_in, bool(frappe.parse_json(approved)), note)}
