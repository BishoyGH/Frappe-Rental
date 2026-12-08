"""Bulk price update with preview (F033): raise or lower rates by a percent, now or from a date.

``preview`` lists every rate that would change. ``apply`` changes the same rows. Without a date the rates change
in place. With a date the old row ends the day before and a copy starting on that date carries the new rate, so
bookings for earlier dates keep their price. Safe to preview as often as needed; apply twice and the second
run raises the new rows again, so the screen applies once per confirmation.
"""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate

from frappe_rental.services.core import rounding

MAX_PERCENT = 500


def _check(percent, effective_from):
	percent = flt(percent)
	if not percent or percent <= -100 or percent > MAX_PERCENT:
		frappe.throw(_("Enter a percent between -100 and {0}, not 0").format(MAX_PERCENT))
	return percent, getdate(effective_from) if effective_from else None


def _cards(rate_cards):
	filters = {"enabled": 1}
	if rate_cards:
		filters["name"] = ["in", list(rate_cards)]
	return frappe.get_all("Rental Rate Card", filters=filters, pluck="name")


def _live(row, effective_from) -> bool:
	"""Rows already over by the effective date are left alone."""
	return not (effective_from and row.valid_to and getdate(row.valid_to) < effective_from)


def preview(percent, effective_from=None, rate_cards=None, rounding_rule=None) -> list[dict]:
	percent, effective_from = _check(percent, effective_from)
	out = []
	for name in _cards(rate_cards):
		card = frappe.get_doc("Rental Rate Card", name)
		card.check_permission("write")
		for row in card.rates:
			if not _live(row, effective_from):
				continue
			new = rounding.round_amount(flt(row.rate) * (100 + percent) / 100, rounding_rule)
			out.append(
				{
					"rate_card": name,
					"row": row.name,
					"time_unit": row.time_unit,
					"old": flt(row.rate),
					"new": new,
				}
			)
	return out


def apply(percent, effective_from=None, rate_cards=None, rounding_rule=None) -> dict:
	rows = preview(percent, effective_from, rate_cards, rounding_rule)
	_percent, effective_from = _check(percent, effective_from)
	by_card: dict[str, dict[str, float]] = {}
	for r in rows:
		by_card.setdefault(r["rate_card"], {})[r["row"]] = r["new"]
	for name, new_rates in by_card.items():
		card = frappe.get_doc("Rental Rate Card", name)
		for row in list(card.rates):
			if row.name not in new_rates:
				continue
			if not effective_from or (row.valid_from and getdate(row.valid_from) >= effective_from):
				row.rate = new_rates[row.name]
				continue
			copy = {
				k: v for k, v in row.as_dict().items() if k not in ("name", "idx", "creation", "modified")
			}
			copy.update({"rate": new_rates[row.name], "valid_from": effective_from})
			row.valid_to = add_days(effective_from, -1)
			card.append("rates", copy)
		card.save()
	return {"changed": len(rows), "rate_cards": sorted(by_card)}
