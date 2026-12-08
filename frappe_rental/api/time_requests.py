"""Early check-in and late check-out requests (F005)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.contracts import time_requests


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to send a request"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def request_time(name: str, kind: str, requested_time: str, note: str | None = None) -> dict:
	require_signed_in()
	_signed_in()
	return time_requests.make(name, kind, requested_time, note)


@frappe.whitelist(methods=["GET", "POST"])
def my_time_requests(name: str) -> list[dict]:
	require_signed_in()
	_signed_in()
	return time_requests.mine(name)


@frappe.whitelist(methods=["GET", "POST"])
def time_request_list(status: str = "Pending") -> list[dict]:
	if status not in ("Pending", "Approved", "Declined") or not frappe.has_permission(
		time_requests.DOCTYPE, "read"
	):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return time_requests.listing(status)


@frappe.whitelist(methods=["POST"])
def decide_time_request(name: str, approve: int | bool, fee: float = 0, note: str | None = None) -> dict:
	if not frappe.has_permission(time_requests.DOCTYPE, "write", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return time_requests.decide(name, bool(int(approve)), fee, note)
