"""Customer and staff messages on a booking (F080)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_signed_in, require_staff
from frappe_rental.services.core import booking_messages


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to send a message"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60)
def send_my_message(name: str, body: str) -> dict:
	require_signed_in()
	_signed_in()
	return booking_messages.customer_send(name, body)


@frappe.whitelist(methods=["GET", "POST"])
def my_messages(name: str) -> list[dict]:
	require_signed_in()
	_signed_in()
	return booking_messages.customer_thread(name)


@frappe.whitelist(methods=["POST"])
def send_staff_message(name: str, body: str) -> dict:
	require_staff()
	return booking_messages.staff_send(name, body)


@frappe.whitelist(methods=["GET", "POST"])
def staff_messages(name: str) -> list[dict]:
	require_staff()
	return booking_messages.staff_thread(name)
