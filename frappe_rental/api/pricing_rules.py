"""Tax rules (F030) and package deals (F029) for the staff app."""

import frappe
from frappe import _

from frappe_rental.services.core import packages, tax_rules


def _can(doctype: str, ptype: str) -> None:
	if not frappe.has_permission(doctype, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def tax_rule_list() -> dict:
	_can(tax_rules.DOCTYPE, "read")
	return {"rows": tax_rules.listing(), "can_edit": bool(frappe.has_permission(tax_rules.DOCTYPE, "create"))}


@frappe.whitelist(methods=["POST"])
def save_tax_rule(
	rule_name: str,
	effect: str = "Exempt",
	tax_template: str | None = None,
	location: str | None = None,
	customer_group: str | None = None,
	customer: str | None = None,
	priority: int = 0,
) -> dict:
	_can(tax_rules.DOCTYPE, "create")
	return {
		"name": tax_rules.save(
			{
				"rule_name": rule_name,
				"effect": effect,
				"tax_template": tax_template,
				"location": location,
				"customer_group": customer_group,
				"customer": customer,
				"priority": priority,
			}
		)
	}


@frappe.whitelist(methods=["POST"])
def toggle_tax_rule(name: str, enabled: int | bool) -> dict:
	_can(tax_rules.DOCTYPE, "write")
	frappe.db.set_value(tax_rules.DOCTYPE, name, "enabled", 1 if int(enabled) else 0)
	return {"name": name, "enabled": 1 if int(enabled) else 0}


@frappe.whitelist(methods=["GET", "POST"])
def package_list(rental_type: str | None = None) -> dict:
	_can(packages.DOCTYPE, "read")
	return {
		"rows": packages.listing(rental_type),
		"can_edit": bool(frappe.has_permission(packages.DOCTYPE, "create")),
	}


@frappe.whitelist(methods=["POST"])
def save_package(
	package_name: str,
	rental_type: str,
	price: float,
	description: str | None = None,
	extras: list | str | None = None,
) -> dict:
	_can(packages.DOCTYPE, "create")
	if isinstance(extras, str):
		extras = frappe.parse_json(extras)
	return {
		"name": packages.save(
			{
				"package_name": package_name,
				"rental_type": rental_type,
				"price": price,
				"description": description,
				"extras": extras or [],
			}
		)
	}


@frappe.whitelist(methods=["POST"])
def toggle_package(name: str, enabled: int | bool) -> dict:
	_can(packages.DOCTYPE, "write")
	frappe.db.set_value(packages.DOCTYPE, name, "enabled", 1 if int(enabled) else 0)
	frappe.clear_document_cache(packages.DOCTYPE, name)
	return {"name": name, "enabled": 1 if int(enabled) else 0}
