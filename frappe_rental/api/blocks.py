"""Blocks from the calendar (F013) and the revenue recognition report (F053)."""

import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.billing import revenue_recognition
from frappe_rental.services.core import blocks
from frappe_rental.services.setup.idempotency import idempotent


@frappe.whitelist(methods=["GET", "POST"])
def block_list(from_datetime: str, to_datetime: str, unit: str | None = None) -> list[dict]:
	if not frappe.has_permission("Rental Block", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return blocks.list_blocks(from_datetime, to_datetime, unit)


@frappe.whitelist(methods=["POST"])
@idempotent
def create_block(
	rental_unit: str,
	reason: str,
	from_datetime: str,
	to_datetime: str | None = None,
	notes: str | None = None,
	idempotency_key: str | None = None,
) -> dict:
	if not frappe.has_permission("Rental Block", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return blocks.create(rental_unit, reason, from_datetime, to_datetime, notes)


@frappe.whitelist(methods=["POST"])
def remove_block(name: str) -> dict:
	require_staff()
	return blocks.remove(name)


@frappe.whitelist(methods=["GET", "POST"])
def revenue_schedule(booking: str) -> dict:
	require_staff()
	return revenue_recognition.schedule(booking)


@frappe.whitelist(methods=["GET", "POST"])
def deferred_revenue(as_of: str | None = None, min_days: int = 28) -> dict:
	require_staff()
	return revenue_recognition.deferred_report(as_of, int(min_days or 0))
