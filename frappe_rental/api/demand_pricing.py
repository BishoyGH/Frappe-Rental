"""Occupancy rules (F023), rate agreements (F026), price suggestions (F245) and seasons (F037) for the staff app."""

import frappe
from frappe import _

from frappe_rental.services.core import demand_pricing, seasons


def _can(doctype: str, ptype: str) -> None:
	if not frappe.has_permission(doctype, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _insert(doctype: str, values: dict) -> dict:
	_can(doctype, "create")
	doc = frappe.get_doc({"doctype": doctype, **{k: v for k, v in values.items() if v not in (None, "")}})
	doc.insert()
	return {"name": doc.name}


def _toggle(doctype: str, name: str, enabled) -> dict:
	_can(doctype, "write")
	flag = 1 if int(enabled) else 0
	frappe.db.set_value(doctype, name, "enabled", flag)
	return {"name": name, "enabled": flag}


@frappe.whitelist(methods=["GET", "POST"])
def demand_rules() -> dict:
	_can(demand_pricing.OCCUPANCY_RULE, "read")
	_can(demand_pricing.AGREEMENT, "read")
	return {
		"occupancy_rules": demand_pricing.listing(demand_pricing.OCCUPANCY_RULE),
		"agreements": demand_pricing.listing(demand_pricing.AGREEMENT),
		"can_edit": bool(frappe.has_permission(demand_pricing.OCCUPANCY_RULE, "create")),
	}


@frappe.whitelist(methods=["POST"])
def save_occupancy_rule(
	rule_name: str, min_occupancy_pct: float, markup_pct: float, rental_type: str | None = None
) -> dict:
	return _insert(
		demand_pricing.OCCUPANCY_RULE,
		{
			"rule_name": rule_name,
			"min_occupancy_pct": min_occupancy_pct,
			"markup_pct": markup_pct,
			"rental_type": rental_type,
		},
	)


@frappe.whitelist(methods=["POST"])
def save_agreement(
	agreement_name: str,
	discount_pct: float,
	customer: str | None = None,
	customer_group: str | None = None,
	rental_type: str | None = None,
	valid_from: str | None = None,
	valid_to: str | None = None,
) -> dict:
	return _insert(
		demand_pricing.AGREEMENT,
		{
			"agreement_name": agreement_name,
			"discount_pct": discount_pct,
			"customer": customer,
			"customer_group": customer_group,
			"rental_type": rental_type,
			"valid_from": valid_from,
			"valid_to": valid_to,
		},
	)


@frappe.whitelist(methods=["POST"])
def toggle_demand_rule(kind: str, name: str, enabled: int | bool) -> dict:
	doctype = {"occupancy": demand_pricing.OCCUPANCY_RULE, "agreement": demand_pricing.AGREEMENT}.get(kind)
	if not doctype:
		frappe.throw(_("Unknown rule kind"))
	return _toggle(doctype, name, enabled)


@frappe.whitelist(methods=["GET", "POST"])
def price_suggestions(from_date: str | None = None, weeks: int = 8) -> list[dict]:
	_can("Rental Booking", "read")
	return demand_pricing.suggestions(from_date, weeks)


@frappe.whitelist(methods=["GET", "POST"])
def season_list() -> dict:
	_can(seasons.DOCTYPE, "read")
	return {
		"rows": seasons.listing(),
		"holiday_lists": seasons.holiday_lists(),
		"can_edit": bool(frappe.has_permission(seasons.DOCTYPE, "create")),
	}


@frappe.whitelist(methods=["POST"])
def save_season(season_name: str, from_date: str, to_date: str, description: str | None = None) -> dict:
	_can(seasons.DOCTYPE, "create")
	return {
		"name": seasons.save(
			{
				"season_name": season_name,
				"from_date": from_date,
				"to_date": to_date,
				"description": description,
			}
		)
	}


@frappe.whitelist(methods=["POST"])
def import_holidays(holiday_list: str, prefix: str = "") -> dict:
	_can(seasons.DOCTYPE, "create")
	return seasons.import_holidays(holiday_list, prefix)
