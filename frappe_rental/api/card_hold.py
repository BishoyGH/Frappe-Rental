"""Card hold endpoints (F055): staff place, capture and release deposit holds."""

import frappe
from frappe import _

from frappe_rental.services import card_holds


def _booking(name: str):
	if not frappe.has_permission("Rental Booking", "write", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_doc("Rental Booking", name)


def _hold(name: str):
	if not frappe.has_permission("Rental Card Hold", "write", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
def place_hold(booking: str, payment_method: str, amount: float | None = None) -> dict:
	return {"hold": card_holds.authorize(_booking(booking), payment_method, amount)}


@frappe.whitelist(methods=["POST"])
def capture_hold(hold: str, amount: float | None = None) -> dict:
	_hold(hold)
	return {"voucher": card_holds.capture(hold, amount)}


@frappe.whitelist(methods=["POST"])
def release_hold(hold: str) -> dict:
	_hold(hold)
	return {"status": card_holds.release(hold)}
