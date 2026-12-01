"""Automatic early-bird and last-minute discounts (F024).

A rule applies from the lead time between the booking start date and today. The best matching percent wins;
rules never stack with each other. The result is folded into the booking discount percent.
"""

import frappe
from frappe import _
from frappe.utils import cint, date_diff, flt, getdate

KINDS = ("Early Bird", "Last Minute")


def validate_definition(doc) -> None:
	if doc.kind not in KINDS:
		frappe.throw(_("Unknown rule kind"))
	if cint(doc.days) < 0:
		frappe.throw(_("Days cannot be negative"))
	if not 0 < flt(doc.percent) <= 100:
		frappe.throw(_("Discount percent must be between 0 and 100"))


def lead_days(start, today=None) -> int:
	return date_diff(getdate(start), getdate(today) if today else getdate())


def matches(rule, lead: int) -> bool:
	if rule.kind == "Early Bird":
		return lead >= cint(rule.days)
	return 0 <= lead <= cint(rule.days)


def best_percent(rental_type, start, today=None) -> float:
	"""Highest discount percent among enabled rules matching the lead time (0 when none)."""
	if not start:
		return 0.0
	lead = lead_days(start, today)
	rules = frappe.get_all(
		"Rental Discount Rule",
		filters={"enabled": 1},
		fields=["kind", "days", "percent", "rental_type"],
	)
	return max(
		(
			flt(r.percent)
			for r in rules
			if (not r.rental_type or r.rental_type == rental_type) and matches(r, lead)
		),
		default=0.0,
	)
