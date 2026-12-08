"""Demand based pricing: occupancy mark-ups (F023), negotiated rate agreements (F026) and price suggestions (F245).

``occupancy_pct`` is the share of a rental type's units that are busy at some point in the requested period. The
best matching Rental Occupancy Rule (highest threshold reached) turns that into a mark-up percent which the pricing
engine adds to the base amount. A Rental Rate Agreement gives a customer or customer group a negotiated discount;
it folds into the booking discount like the automatic early-bird rules, and the best one wins (they do not stack).
Suggestions only read bookings and never change a price.
"""

from datetime import datetime, time, timedelta

import frappe
from frappe import _
from frappe.utils import flt, get_datetime, getdate

OCCUPANCY_RULE = "Rental Occupancy Rule"
AGREEMENT = "Rental Rate Agreement"
HIGH_DEMAND_PCT = 80
LOW_DEMAND_PCT = 30
CACHE = "Rental Availability Cache"


def validate_occupancy_rule(doc) -> None:
	if not 0 <= flt(doc.min_occupancy_pct) <= 100:
		frappe.throw(_("Occupancy must be between 0 and 100"))
	if not 0 < flt(doc.markup_pct) <= 500:
		frappe.throw(_("The price increase must be more than 0 and at most 500 percent"))


def validate_agreement(doc) -> None:
	if not doc.customer and not doc.customer_group:
		frappe.throw(_("Choose a customer or a customer group"))
	if not 0 < flt(doc.discount_pct) <= 100:
		frappe.throw(_("Discount percent must be between 0 and 100"))
	if doc.valid_from and doc.valid_to and getdate(doc.valid_to) < getdate(doc.valid_from):
		frappe.throw(_("Valid to cannot be before valid from"))


def occupancy_pct(rental_type, start, end, exclude_booking: str | None = None) -> float:
	"""Percent of the type's units with a booking, block or hold inside [start, end)."""
	units = frappe.get_all(
		"Rental Unit", filters={"rental_type": rental_type, "is_group": 0}, pluck="name", limit=5000
	)
	if not units or not start or not end:
		return 0.0
	values = {"units": tuple(units), "start": get_datetime(start), "end": get_datetime(end)}
	extra = ""
	if exclude_booking:
		extra = " and not (source_doctype = 'Rental Booking' and source_name = %(ex)s)"
		values["ex"] = exclude_booking
	busy = frappe.db.sql(
		f"select count(distinct rental_unit) from `tab{CACHE}` where rental_unit in %(units)s"
		f" and busy_from < %(end)s and (busy_to is null or busy_to > %(start)s){extra}",
		values,
	)[0][0]
	return flt(100 * busy / len(units), 1)


def markup_pct(rental_type, start, end, exclude_booking: str | None = None) -> float:
	"""Mark-up percent of the highest occupancy rule reached (0 when none, or no rule is defined)."""
	rules = frappe.get_all(
		OCCUPANCY_RULE, filters={"enabled": 1}, fields=["rental_type", "min_occupancy_pct", "markup_pct"]
	)
	rules = [r for r in rules if not r.rental_type or r.rental_type == rental_type]
	if not rules:  # nothing to apply: skip the occupancy query
		return 0.0
	level = occupancy_pct(rental_type, start, end, exclude_booking)
	return max((flt(r.markup_pct) for r in rules if level >= flt(r.min_occupancy_pct)), default=0.0)


def agreement_pct(customer, rental_type, on_date=None) -> float:
	"""Best negotiated discount that covers the customer (by name or customer group) on that date."""
	if not customer:
		return 0.0
	group = frappe.db.get_value("Customer", customer, "customer_group")
	day = getdate(on_date) if on_date else getdate()
	best = 0.0
	for row in frappe.get_all(
		AGREEMENT,
		filters={"enabled": 1},
		fields=["customer", "customer_group", "rental_type", "discount_pct", "valid_from", "valid_to"],
	):
		if row.customer and row.customer != customer:
			continue
		if not row.customer and row.customer_group != group:
			continue
		if row.rental_type and row.rental_type != rental_type:
			continue
		if row.valid_from and day < getdate(row.valid_from):
			continue
		if row.valid_to and day > getdate(row.valid_to):
			continue
		best = max(best, flt(row.discount_pct))
	return best


def combine(*percents: float) -> float:
	"""Stack percents multiplicatively: 10 and 5 give 14.5."""
	left = 1.0
	for pct in percents:
		left *= 1 - flt(pct) / 100
	return 100 * (1 - left)


def utilisation(rental_type, start, end) -> float:
	"""Booked unit time as a percent of all unit time in [start, end), from the availability cache."""
	units = frappe.get_all(
		"Rental Unit", filters={"rental_type": rental_type, "is_group": 0}, pluck="name", limit=5000
	)
	if not units:
		return 0.0
	rows = frappe.db.sql(
		f"select busy_from, busy_to from `tab{CACHE}` where rental_unit in %(units)s"
		" and busy_from < %(end)s and (busy_to is null or busy_to > %(start)s)",
		{"units": tuple(units), "start": start, "end": end},
		as_dict=True,
	)
	span = (end - start).total_seconds()
	busy = sum(
		(
			min(get_datetime(r.busy_to) if r.busy_to else end, end) - max(get_datetime(r.busy_from), start)
		).total_seconds()
		for r in rows
	)
	return flt(min(100.0, 100 * busy / (span * len(units))), 1)


def suggestions(from_date=None, weeks: int = 8) -> list[dict]:
	"""F245: per rental type and week, utilisation and a hint to raise or lower the price."""
	weeks = max(1, min(int(weeks), 26))
	first = getdate(from_date) if from_date else getdate()
	out = []
	for rental_type in frappe.get_all("Rental Type", pluck="name", order_by="name asc"):
		for i in range(weeks):
			start = datetime.combine(first + timedelta(weeks=i), time.min)
			end = start + timedelta(days=7)
			level = utilisation(rental_type, start, end)
			action, pct = "keep", 0
			if level >= HIGH_DEMAND_PCT:
				action, pct = "raise", min(25, round((level - HIGH_DEMAND_PCT) / 2) + 5)
			elif level <= LOW_DEMAND_PCT:
				action, pct = "lower", min(25, round((LOW_DEMAND_PCT - level) / 2) + 5)
			out.append(
				{
					"rental_type": rental_type,
					"week_start": start.date(),
					"utilisation": level,
					"action": action,
					"suggested_pct": pct,
				}
			)
	return out


def listing(doctype: str) -> list[dict]:
	return frappe.get_list(doctype, fields=["*"], order_by="modified desc", limit=200)
