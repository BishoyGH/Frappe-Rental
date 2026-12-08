"""Payment plan endpoints (F059)."""

import frappe
from frappe import _

from frappe_rental.services.contracts import payment_plans as service


def _need(ptype: str) -> None:
	if not frappe.has_permission(service.DOCTYPE, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
def create_plan(
	booking: str, count: int, first_due: str, every: str = "Month", total: float | None = None
) -> dict:
	_need("create")
	if not frappe.has_permission("Rental Booking", "read", booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"plan": service.create(booking, int(count), first_due, every, float(total) if total else None)}


@frappe.whitelist(methods=["POST"])
def mark_instalment_paid(plan: str, idx: int, reference: str | None = None) -> dict:
	_need("write")
	return service.mark_paid(plan, int(idx), reference)


@frappe.whitelist(methods=["POST"])
def cancel_plan(plan: str) -> dict:
	_need("write")
	service.cancel(plan)
	return {"status": "Cancelled"}


@frappe.whitelist(methods=["GET", "POST"])
def for_booking(booking: str) -> dict | None:
	_need("read")
	name = frappe.db.get_value(service.DOCTYPE, {"booking": booking, "status": ["!=", "Cancelled"]})
	return frappe.get_doc(service.DOCTYPE, name).as_dict() if name else None
