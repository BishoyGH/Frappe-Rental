"""Promo codes (F022): percent or fixed discounts with validity, type, minimum and usage limits.

A promo is turned into a percent of the pre-promo booking total, so the discount flows through the line
amounts and the ERPNext documents stay equal to the booking totals.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

DISCOUNT_TYPES = ("Percent", "Fixed")


def validate_definition(doc) -> None:
	if doc.discount_type not in DISCOUNT_TYPES:
		frappe.throw(_("Unknown discount type"))
	if flt(doc.value) <= 0:
		frappe.throw(_("Value must be greater than zero"))
	if doc.discount_type == "Percent" and flt(doc.value) > 100:
		frappe.throw(_("A percent discount cannot exceed 100"))
	if doc.valid_from and doc.valid_to and getdate(doc.valid_to) < getdate(doc.valid_from):
		frappe.throw(_("Valid To is before Valid From"))
	if cint(doc.max_uses) < 0:
		frappe.throw(_("Max Uses cannot be negative"))


def uses(code: str, exclude_booking: str | None = None) -> int:
	filters = {"promo_code": code, "docstatus": ["<", 2], "status": ["not in", ("Cancelled", "No Show")]}
	if exclude_booking:
		filters["name"] = ["!=", exclude_booking]
	return frappe.db.count("Rental Booking", filters)


def check(code: str, *, rental_type=None, on_date=None, amount=0.0, booking=None):
	"""Return the promo values when the code applies, else raise a validation error."""
	promo = frappe.db.get_value(
		"Rental Promo Code",
		code,
		[
			"enabled",
			"discount_type",
			"value",
			"valid_from",
			"valid_to",
			"rental_type",
			"min_amount",
			"max_uses",
		],
		as_dict=True,
	)
	if not promo or not promo.enabled:
		frappe.throw(_("Promo code {0} is not valid").format(code))
	day = getdate(on_date) if on_date else getdate()
	if (promo.valid_from and day < getdate(promo.valid_from)) or (
		promo.valid_to and day > getdate(promo.valid_to)
	):
		frappe.throw(_("Promo code {0} is not valid on this date").format(code))
	if promo.rental_type and rental_type and promo.rental_type != rental_type:
		frappe.throw(_("Promo code {0} does not apply to this item type").format(code))
	if flt(promo.min_amount) and flt(amount) < flt(promo.min_amount):
		frappe.throw(_("Promo code {0} needs a booking of at least {1}").format(code, promo.min_amount))
	if cint(promo.max_uses) and uses(code, booking) >= cint(promo.max_uses):
		frappe.throw(_("Promo code {0} has been used up").format(code))
	return promo


def percent_for(promo, base_total: float) -> float:
	"""Equivalent percent of ``base_total`` (a fixed amount never exceeds the booking)."""
	if promo.discount_type == "Percent":
		return min(100.0, flt(promo.value))
	if flt(base_total) <= 0:
		return 0.0
	return min(100.0, flt(promo.value) / flt(base_total) * 100)
