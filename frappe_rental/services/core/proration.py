"""Proration for a part of a billing period (F041): mid-cycle start, end and plan changes.

All dates are whole days and the period includes both ends. A period of 30 days with 10 of them used is one
third of the price. Amounts are rounded to the currency precision with ``flt``; the pieces of a plan change
add up to the sum of the two prorated parts, so a rounding cent is never lost between them.
"""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, flt, getdate


def period_days(start, end) -> int:
	days = date_diff(getdate(end), getdate(start)) + 1
	if days < 1:
		frappe.throw(_("The period must end on or after its start"))
	return days


def fraction(period_start, period_end, from_date=None, to_date=None) -> float:
	"""Share of the period between ``from_date`` and ``to_date`` (defaults: the whole period)."""
	total = period_days(period_start, period_end)
	start = max(getdate(from_date or period_start), getdate(period_start))
	end = min(getdate(to_date or period_end), getdate(period_end))
	used = date_diff(end, start) + 1
	return max(0, used) / total


def prorate(amount, period_start, period_end, from_date=None, to_date=None, precision: int = 2) -> float:
	return flt(flt(amount) * fraction(period_start, period_end, from_date, to_date), precision)


def plan_change(old_amount, new_amount, period_start, period_end, change_date, precision: int = 2) -> dict:
	"""Charge the old plan up to the day before ``change_date`` and the new plan from it."""
	change = getdate(change_date)
	start, end = getdate(period_start), getdate(period_end)
	if not start < change <= end:
		frappe.throw(_("The change date must fall inside the period, after its first day"))
	before = prorate(old_amount, start, end, start, add_days(change, -1), precision)
	after = prorate(new_amount, start, end, change, end, precision)
	return {"old_part": before, "new_part": after, "total": flt(before + after, precision)}
