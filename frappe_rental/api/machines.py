"""Printer and copier setup: brands and models, spare part mapping, invoice line text (F297 to F305)."""

import frappe
from frappe import _

from frappe_rental.services.machines import machines
from frappe_rental.services.setup import line_text


def _read(doctype: str) -> None:
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def brands() -> list[dict]:
	_read("Rental Brand")
	return machines.brands()


@frappe.whitelist(methods=["POST"])
def add_brand(brand_name: str, brand_name_ar: str | None = None, models: str | list | None = None) -> str:
	frappe.has_permission("Rental Brand", "create", throw=True)
	return machines.add_brand(brand_name, brand_name_ar, frappe.parse_json(models) or [])


@frappe.whitelist(methods=["POST"])
def add_model(brand: str, model_name: str, print_type: str | None = None) -> dict:
	frappe.has_permission("Rental Brand", "write", throw=True)
	if print_type not in (None, "", "Mono", "Colour"):
		frappe.throw(_("Print type is Mono or Colour"))
	machines.add_model(brand, model_name, print_type)
	return {"brand": brand}


@frappe.whitelist(methods=["GET", "POST"])
def parts(print_type: str | None = None, mapped: str | None = None) -> list[dict]:
	_read("Rental Part Preset")
	return machines.parts(print_type, mapped)


@frappe.whitelist(methods=["POST"])
def map_part(part: str, item_code: str | None = None) -> dict:
	frappe.has_permission("Rental Part Preset", "write", throw=True)
	return machines.map_part(part, item_code)


@frappe.whitelist(methods=["POST"])
def create_part_item(part: str) -> dict:
	frappe.has_permission("Rental Part Preset", "write", throw=True)
	return {"item_code": machines.create_item(part)}


@frappe.whitelist(methods=["GET", "POST"])
def parts_for_unit(unit: str) -> list[dict]:
	frappe.has_permission("Rental Unit", "read", unit, throw=True)
	return machines.parts_for_unit(unit)


@frappe.whitelist(methods=["GET", "POST"])
def line_text_settings() -> dict:
	"""The line text templates in Rental Settings with what each can use."""
	_read("Rental Settings")
	return {
		kind: {
			"template": frappe.db.get_single_value("Rental Settings", f"{kind}_line_template") or "",
			"default": line_text.default_template(kind),
			"placeholders": line_text.placeholders(kind),
		}
		for kind in line_text.KINDS
	}


@frappe.whitelist(methods=["POST"])
def save_line_text(kind: str, template: str | None = None) -> dict:
	if kind not in line_text.KINDS:
		frappe.throw(_("Unknown line kind {0}").format(kind))
	frappe.has_permission("Rental Settings", "write", throw=True)
	bad = line_text.unknown(template or "", kind)
	if bad:
		frappe.throw(_("Unknown placeholders: {0}").format(", ".join("{" + b + "}" for b in bad)))
	settings = frappe.get_doc("Rental Settings")
	settings.set(f"{kind}_line_template", (template or "").strip())
	settings.save()
	return line_text.preview(template or "", kind)


@frappe.whitelist(methods=["GET", "POST"])
def preview_line_text(kind: str, template: str | None = None) -> dict:
	_read("Rental Settings")
	return line_text.preview(template or "", kind)
