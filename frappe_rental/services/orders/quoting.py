"""Price a Rental Order (R041): load the rate card, call the pure engine, copy the result onto the lines.

`services.core.pricing.quote` stays the only place that does period maths. This module loads what it needs
from the database, then writes `rate`, `units`, `amount` on each line and the totals on the order.

- A line with a machine kind takes its default price from the rate card (`rate_card.default_price`). The
  price is copied onto the line once and marked agreed, so the customer's own price can replace it later.
- A line with `price_agreed` replaces the rate-card rate in the engine; every other part of the quote
  (period, tiers, discount, mandatory charges) is unchanged.
- An open-ended order is quoted for one billing period, so the totals read "per period".
"""

import frappe
from dateutil.relativedelta import relativedelta
from frappe import _
from frappe.utils import cint, flt, get_datetime

from frappe_rental.services.contracts import approvals
from frappe_rental.services.core import pricing, rate_card, rounding
from frappe_rental.services.orders import packages

PERIOD_MONTHS = {"Monthly": 1, "Quarterly": 3, "Yearly": 12}
FREQUENCY_UNIT = {"Weekly": "Week", "Monthly": "Month", "Quarterly": "Month", "Yearly": "Year"}


def precision() -> int:
	return cint(frappe.db.get_default("currency_precision")) or 2


def load_rate_card(name: str) -> dict:
	card = frappe.get_cached_doc("Rental Rate Card", name)
	if not card.enabled:
		frappe.throw(_("Rate card {0} is disabled").format(name))
	rates = [r.as_dict() for r in card.rates]
	charges = []
	for row in card.charges:
		charge = frappe.get_cached_doc("Rental Charge", row.charge).as_dict()
		charge["is_mandatory"] = row.is_mandatory
		charges.append(charge)
	season_names = {r["season"] for r in rates if r.get("season")}
	seasons = (
		{
			s.name: (s.from_date, s.to_date)
			for s in frappe.get_all(
				"Rental Season",
				filters={"name": ["in", list(season_names)]},
				fields=["name", "from_date", "to_date"],
			)
		}
		if season_names
		else {}
	)
	return {
		"currency": card.currency,
		"rounding_mode": card.rounding_mode,
		"minimum_charge": card.minimum_charge,
		"rates": rates,
		"charges": charges,
		"seasons": seasons,
		"kind_prices": [r.as_dict() for r in card.get("kind_prices") or []],
		"overage_tiers": [r.as_dict() for r in card.get("overage_tiers") or []],
	}


def card_for(order, line) -> dict | None:
	"""The line's rate card: its item's. A request that names only a kind uses the card of the first item of
	the order's type that has a default price for that kind."""
	name = line.rental_item and frappe.db.get_value("Rental Item", line.rental_item, "rate_card")
	if not name and line.kind:
		for card in frappe.get_all(
			"Rental Item",
			filters={"rental_type": order.rental_type, "rate_card": ["is", "set"]},
			pluck="rate_card",
			order_by="name",
		):
			if frappe.db.exists("Rental Rate Card Kind Price", {"parent": card, "kind": line.kind}):
				name = card
				break
	return load_rate_card(name) if name else None


def tax_rate(template: str | None) -> float:
	"""Sum of "On Net Total" rates in a Sales Taxes and Charges Template."""
	if not template:
		return 0.0
	rows = frappe.get_all(
		"Sales Taxes and Charges",
		filters={
			"parent": template,
			"parenttype": "Sales Taxes and Charges Template",
			"charge_type": "On Net Total",
		},
		pluck="rate",
	)
	return flt(sum(flt(r) for r in rows))


def deposit_amount(rental_type: str, grand_total: float, prec: int) -> float:
	rule_name = frappe.db.get_value("Rental Type", rental_type, "deposit_rule")
	if not rule_name:
		return 0.0
	rule = frappe.get_cached_doc("Rental Deposit Rule", rule_name)
	if rule.deposit_type == "Fixed":
		return flt(rule.amount, prec)
	return flt(flt(grand_total) * flt(rule.percent) / 100, prec)


def period_end(start, frequency: str):
	"""One billing period after `start` (open-ended orders are quoted for one period)."""
	start = get_datetime(start)
	if frequency == "Weekly":
		return start + relativedelta(weeks=1)
	months = PERIOD_MONTHS.get(frequency)
	if not months:
		frappe.throw(_("An open-ended order needs a billing frequency other than One-off"))
	return start + relativedelta(months=months)


def line_range(doc, line):
	"""Start and end of the line's period; an open-ended order ends one billing period after the start."""
	start = line.get("from_datetime") or doc.start_datetime
	end = line.get("to_datetime") or doc.end_datetime
	if not end:
		end = period_end(start, doc.billing_frequency)
	return get_datetime(start), get_datetime(end)


def kind_row(card: dict | None, kind: str | None) -> dict | None:
	wanted = (kind or "").strip().lower()
	for row in (card or {}).get("kind_prices") or []:
		if (row.get("kind") or "").strip().lower() == wanted:
			return row
	return None


def apply_kind_price(line, card: dict | None) -> None:
	"""Copy the rate card's default price for the line's kind onto the line, once (R3 `default_price`)."""
	if not line.kind or flt(line.rate) or not card:
		return
	default = rate_card.default_price(card, line.kind)
	if default is None:
		return
	line.rate = default
	line.price_agreed = 1
	row = kind_row(card, line.kind)
	if row and flt(row.get("overage_rate")) and not flt(line.overage_rate):
		line.overage_rate = flt(row["overage_rate"])


def quote_line(doc, line, start, end, card: dict, prec: int | None = None) -> dict:
	"""The engine's answer for the line over [start, end), with the line's agreed rate when it has one."""
	prec = prec or precision()
	customer_group = doc.customer and frappe.db.get_value("Customer", doc.customer, "customer_group")
	timezone = doc.location and frappe.db.get_value("Location", doc.location, "rental_timezone")
	request = {
		"from_datetime": start,
		"to_datetime": end,
		"timezone": timezone,
		"qty": line.qty,
		"rental_unit": line.rental_unit,
		"customer_group": customer_group,
		"seasons": card["seasons"],
		"rate_overrides": [{"rate": flt(line.rate)}] if line.price_agreed and flt(line.rate) else [],
		"group_discount_pct": line.discount_pct,
		"precision": prec,
	}
	try:
		return pricing.quote_with_hooks(request, card)
	except pricing.PricingError as e:
		frappe.throw(_("Row {0}: {1}").format(line.idx, _(str(e))))


def line_amount(result: dict, prec: int) -> float:
	rounded = rounding.round_amount(
		result["base_amount"] - result["discount_amount"], rounding.current_rule(), prec
	)
	return flt(rounded + sum(c["amount"] for c in result["charges"]), prec)


def price_line(doc, line, prec: int) -> None:
	"""Set time unit, units, rate and amount on one line."""
	card = card_for(doc, line)
	apply_kind_price(line, card)
	if not card:
		# A line asked for before any item is chosen: the agreed rate is for one billing period.
		if not flt(line.rate):
			frappe.throw(_("Row {0}: set a rate, or choose a Rental Item with a rate card").format(line.idx))
		line.price_agreed = 1
		line.time_unit = FREQUENCY_UNIT.get(doc.billing_frequency, "Month")
		line.units = 1
		line.discount_amount = flt(flt(line.rate) * flt(line.qty) * flt(line.discount_pct) / 100, prec)
		line.amount = flt(flt(line.rate) * flt(line.qty) - flt(line.discount_amount), prec)
		line.applied_rule = _("Agreed rate")
		return
	start, end = line_range(doc, line)
	result = quote_line(doc, line, start, end, card, prec)
	line.time_unit = result["time_unit"]
	line.units = result["units"]
	line.rate = flt(result["rate"], prec)
	line.discount_amount = result["discount_amount"]
	line.amount = line_amount(result, prec)
	line.applied_rule = result["applied_rule"]


def signature(doc, line) -> str:
	"""What the line's price depends on. Equal signatures mean the stored price still stands."""
	return "|".join(
		str(v)
		for v in (
			line.rental_item,
			line.rental_unit,
			line.kind,
			flt(line.qty),
			flt(line.rate) if line.price_agreed else "",
			cint(line.price_agreed),
			flt(line.discount_pct),
			line.from_datetime or doc.start_datetime,
			line.to_datetime or doc.end_datetime,
			doc.billing_frequency if doc.open_ended else "",
		)
	)


def price_order(doc) -> None:
	"""Price every line, then taxes, totals and deposit. Safe to run again.

	Once an order is confirmed a line is priced again only when something it depends on changed, so a later
	edit to the rate card never moves a signed price.
	"""
	prec = precision()
	signed = not doc.is_new() and doc.status in ("Confirmed", "Active")
	for line in doc.lines:
		if signed and line.signature and line.signature == signature(doc, line):
			continue
		price_line(doc, line, prec)
		line.signature = signature(doc, line)
	packages.apply(doc, prec)
	doc.net_total = flt(sum(flt(line.amount) for line in doc.lines), prec)
	doc.total_taxes = flt(doc.net_total * tax_rate(doc.taxes_and_charges) / 100, prec)
	doc.grand_total = flt(doc.net_total + doc.total_taxes, prec)
	doc.deposit_required = 0 if doc.deposit_waived else deposit_amount(doc.rental_type, doc.grand_total, prec)
	approvals.enforce_discount(doc)
