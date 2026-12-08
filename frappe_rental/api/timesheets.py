"""Time entry, timer, approvals, unbilled hours and parts used (F252, F253, F255, F256, F258)."""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in, require_staff
from frappe_rental.services.contracts import time_entry, timesheets
from frappe_rental.services.machines import visit_parts
from frappe_rental.services.setup.idempotency import idempotent


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to log time"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def my_bookings() -> list[dict]:
	require_signed_in()
	_signed_in()
	return time_entry.my_bookings()


@frappe.whitelist(methods=["GET", "POST"])
def my_contracts() -> list[dict]:
	require_signed_in()
	_signed_in()
	return time_entry.my_contracts()


@frappe.whitelist(methods=["GET", "POST"])
def my_totals(day: str | None = None) -> dict:
	require_signed_in()
	_signed_in()
	return time_entry.totals(day)


@frappe.whitelist(methods=["POST"])
@idempotent
def log_time(
	booking: str | None = None,
	hours: float | None = None,
	day: str | None = None,
	note: str | None = None,
	parts: list | str | None = None,
	contract: str | None = None,
	readings: list | str | None = None,
	visit: str | None = None,
) -> dict:
	require_staff()
	_signed_in()
	if isinstance(parts, str):
		parts = frappe.parse_json(parts)
	if isinstance(readings, str):
		readings = frappe.parse_json(readings)
	return time_entry.log(
		booking or None,
		hours=hours,
		day=day,
		note=note,
		parts=parts,
		contract=contract,
		readings=readings,
		visit=visit,
	)


@frappe.whitelist(methods=["GET", "POST"])
def booking_meters(booking: str | None = None, contract: str | None = None) -> list[dict]:
	"""Meters the technician can read while logging time on this booking or contract."""
	require_staff()
	_signed_in()
	return time_entry.meters_for(booking or None, contract or None)


@frappe.whitelist(methods=["GET", "POST"])
def timer_status() -> dict | None:
	require_staff()
	_signed_in()
	return time_entry.timer_status()


@frappe.whitelist(methods=["POST"])
def timer_start(booking: str, note: str | None = None) -> dict:
	require_staff()
	_signed_in()
	return time_entry.timer_start(booking, note)


@frappe.whitelist(methods=["POST"])
def timer_stop() -> dict:
	require_staff()
	_signed_in()
	return time_entry.timer_stop()


@frappe.whitelist(methods=["POST"])
def timer_discard() -> None:
	require_staff()
	_signed_in()
	time_entry.timer_discard()


@frappe.whitelist(methods=["GET", "POST"])
def pending_approvals() -> list[dict]:
	require_staff()
	return timesheets.pending_approvals()


@frappe.whitelist(methods=["POST"])
def approve_timesheet(name: str) -> dict:
	require_staff()
	return timesheets.approve(name)


@frappe.whitelist(methods=["POST"])
def reject_timesheet(name: str, reason: str | None = None) -> dict:
	require_staff()
	return timesheets.reject(name, reason)


@frappe.whitelist(methods=["GET", "POST"])
def unbilled_hours(days: int | None = None) -> list[dict]:
	require_staff()
	timesheets._need_manager()
	return timesheets.unbilled(days)


@frappe.whitelist(methods=["POST"])
def bill_unbilled(name: str) -> list[str]:
	require_staff()
	return timesheets.bill_now(name)


@frappe.whitelist(methods=["GET", "POST"])
def booking_parts(booking: str) -> list[dict]:
	if not frappe.has_permission("Rental Booking", "read", booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return visit_parts.for_booking(booking)


@frappe.whitelist(methods=["POST"])
def add_part(
	booking: str,
	item_code: str,
	qty: float = 1,
	warehouse: str | None = None,
	timesheet: str | None = None,
) -> dict:
	if not frappe.has_permission("Rental Visit Part", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"name": visit_parts.add(booking, item_code, qty, warehouse, timesheet)}


@frappe.whitelist(methods=["POST"])
def issue_part(name: str) -> dict:
	if not frappe.has_permission("Rental Visit Part", "write", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return visit_parts.issue(name)


@frappe.whitelist(methods=["GET", "POST"])
def rate_rules() -> list[dict]:
	require_staff()
	return timesheets.rate_rules()


@frappe.whitelist(methods=["POST"])
def save_rate_rules(rules: list | str | None = None) -> list[dict]:
	require_staff()
	if isinstance(rules, str):
		rules = frappe.parse_json(rules)
	return timesheets.save_rate_rules(rules or [])
