"""Notification delivery log for staff (F122)."""

import frappe
from frappe import _

from frappe_rental.services import notification_log


def _staff() -> None:
	if not frappe.has_permission("Rental Event Log", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def list_messages(status: str | None = None, reference: str | None = None, limit: int = 50) -> list[dict]:
	_staff()
	return notification_log.list_messages(status, reference, limit)


@frappe.whitelist(methods=["POST"])
def resend(name: str) -> dict:
	if not frappe.has_permission("Rental Settings", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return notification_log.resend(name)
