"""Billing holiday endpoints (F045): pause and resume invoicing of a booking."""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services.billing import billing_holiday


@frappe.whitelist(methods=["POST"])
def pause(booking: str, from_date: str, to_date: str) -> dict:
	require_staff()
	return billing_holiday.pause(booking, from_date, to_date)


@frappe.whitelist(methods=["POST"])
def resume(booking: str, from_date: str | None = None, to_date: str | None = None) -> dict:
	require_staff()
	return billing_holiday.resume(booking, from_date, to_date)
