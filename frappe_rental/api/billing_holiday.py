"""Billing holiday endpoints (F045): pause and resume invoicing of a booking."""

import frappe

from frappe_rental.services import billing_holiday


@frappe.whitelist(methods=["POST"])
def pause(booking: str, from_date: str, to_date: str) -> dict:
	return billing_holiday.pause(booking, from_date, to_date)


@frappe.whitelist(methods=["POST"])
def resume(booking: str, from_date: str | None = None, to_date: str | None = None) -> dict:
	return billing_holiday.resume(booking, from_date, to_date)
