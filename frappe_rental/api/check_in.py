"""Staff review of customers' self check-ins (F069)."""

import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.core import self_checkin
from frappe_rental.services.setup import pii


@frappe.whitelist(methods=["POST"])
def decide(check_in: str, approved: bool, note: str | None = None) -> dict:
	if not frappe.has_permission(self_checkin.DOCTYPE, "write", check_in):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"status": self_checkin.verify(check_in, bool(frappe.parse_json(approved)), note)}


@frappe.whitelist(methods=["GET", "POST"])
def masked_id(check_in: str) -> dict:
	"""The ID number with all but the last four characters hidden (F171)."""
	require_staff()
	return pii.masked(self_checkin.DOCTYPE, check_in)


@frappe.whitelist(methods=["POST"])
def reveal_id(check_in: str, reason: str) -> dict:
	"""Rental Admin or Manager: the full ID number, logged on the check-in with the reason (F171)."""
	require_staff()
	return {"id_number": pii.reveal(self_checkin.DOCTYPE, check_in, "id_number", reason)}


@frappe.whitelist(methods=["GET", "POST"])
def id_reveal_log(check_in: str) -> list[dict]:
	require_staff()
	return pii.reveal_log(self_checkin.DOCTYPE, check_in)
