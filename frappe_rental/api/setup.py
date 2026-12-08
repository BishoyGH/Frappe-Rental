import json

import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.core import rental_type as rental_type_service
from frappe_rental.services.setup import sample_data, setup_ui, wizard


@frappe.whitelist(methods=["POST"])
def install_presets() -> list[str]:
	"""Install the bundled Rental Type presets (button on the Rental Type list)."""
	if not frappe.has_permission("Rental Type", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return rental_type_service.install_presets()


def _industry_args(keys, category, lang) -> tuple:
	if isinstance(keys, str):
		keys = json.loads(keys) if keys else None
	if keys is not None and not (isinstance(keys, list) and all(isinstance(k, str) for k in keys)):
		frappe.throw(_("keys must be a list of preset keys"))
	if category is not None and not isinstance(category, str):
		frappe.throw(_("Category is not valid"))
	if lang is not None and not (isinstance(lang, str) and len(lang) <= 10):
		frappe.throw(_("Language is not valid"))
	return keys, category or None, lang or None


@frappe.whitelist(methods=["GET", "POST"])
def industry_catalogue(
	category: str | None = None, search: str | None = None, lang: str | None = None
) -> dict:
	"""Industry presets for the picker (names in ``lang``, session language by default), with installed flags."""
	if not frappe.has_permission("Rental Type", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe_rental.services.setup import industry_presets

	_k, category, lang = _industry_args(None, category, lang)
	return {
		"categories": industry_presets.categories(),
		"groups": industry_presets.groups(lang),
		"language": industry_presets.language(lang),
		"industries": industry_presets.catalogue(category, search, lang),
	}


@frappe.whitelist(methods=["GET", "POST"])
def industry_preview(
	keys: str | list | None = None, category: str | None = None, lang: str | None = None
) -> dict:
	"""What installing these presets would create. Nothing is saved."""
	if not frappe.has_permission("Rental Type", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe_rental.services.setup import industry_presets

	keys, category, lang = _industry_args(keys, category, lang)
	return industry_presets.preview(keys, category, lang)


@frappe.whitelist(methods=["POST"])
def install_industries(
	keys: str | list | None = None,
	category: str | None = None,
	lang: str | None = None,
	sample_prices: int | bool = 0,
) -> list[str]:
	"""Install the chosen industry presets (JSON list of keys; omit for all, or limit by category)."""
	if not frappe.has_permission("Rental Type", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe_rental.services.setup import industry_presets

	keys, category, lang = _industry_args(keys, category, lang)
	if int(sample_prices or 0) and not all(
		frappe.has_permission(d, "create") for d in ("Rental Item", "Rental Rate Card")
	):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return industry_presets.install(keys, category, lang, bool(int(sample_prices or 0)))


@frappe.whitelist(methods=["POST"])
def uninstall_industries(keys: str | list | None = None, category: str | None = None) -> dict:
	"""Remove installed presets nothing uses; the rest are kept and listed with the reason."""
	if not frappe.has_permission("Rental Type", "delete"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe_rental.services.setup import industry_presets

	keys, category, _lang = _industry_args(keys, category, None)
	if keys is None and not category:
		frappe.throw(_("Choose presets or a category to remove"))
	return industry_presets.uninstall(keys, category)


@frappe.whitelist(methods=["POST"])
def update_industries(
	keys: str | list | None = None, category: str | None = None, lang: str | None = None
) -> dict:
	"""Add what a newer preset has and the installed type lacks. Nothing is overwritten."""
	if not frappe.has_permission("Rental Type", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe_rental.services.setup import industry_presets

	keys, category, lang = _industry_args(keys, category, lang)
	return industry_presets.update(keys, category, lang)


@frappe.whitelist(methods=["GET", "POST"])
def type_terms(rental_type: str) -> dict:
	"""The words a Rental Type uses for its items and customers, e.g. {"unit": "Room", "customer": "Guest"} (F261)."""
	if not isinstance(rental_type, str) or not frappe.has_permission("Rental Type", "read", doc=rental_type):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	raw = frappe.db.get_value("Rental Type", rental_type, "terminology")
	try:
		terms = json.loads(raw) if raw else {}
	except ValueError:
		terms = {}
	return {k: str(terms[k]) for k in ("unit", "customer") if isinstance(terms.get(k), str) and terms[k]}


@frappe.whitelist(methods=["GET", "POST"])
def wizard_options() -> list[dict]:
	"""Business types the setup wizard offers."""
	_wizard_permission()
	return wizard.business_types()


@frappe.whitelist(methods=["GET", "POST"])
def template_gallery() -> list[dict]:
	"""Hotel, car, equipment and studio starting points with an icon and a plain description (F215)."""
	_wizard_permission()
	return wizard.gallery()


@frappe.whitelist(methods=["GET", "POST"])
def wizard_plan(kind: str) -> list[dict]:
	"""What the wizard would create for a business type."""
	_wizard_permission()
	return wizard.plan(kind)


@frappe.whitelist(methods=["POST"])
def wizard_apply(kind: str, location: str | None = None, sample: int = 1) -> dict:
	"""Run the wizard: install the types and (optionally) one sample item per type."""
	_wizard_permission()
	return wizard.apply(kind, location, bool(int(sample)))


def _wizard_permission() -> None:
	for doctype in ("Rental Type", "Rental Item", "Rental Rate Card"):
		if not frappe.has_permission(doctype, "create"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)


def _obj(value, label: str) -> dict:
	data = json.loads(value) if isinstance(value, str) and value else (value or {})
	if not isinstance(data, dict):
		frappe.throw(_("{0} must be an object").format(label))
	return data


@frappe.whitelist(methods=["GET", "POST"])
def get_records(
	doctype: str,
	search: str | None = None,
	filters: str | dict | None = None,
	start: int = 0,
	page_length: int = 50,
) -> dict:
	"""List rows for a setup screen (Rental Type, Rental Item, Rental Unit, Customer)."""
	require_staff()
	return setup_ui.get_records(doctype, search, _obj(filters, _("Filters")), start, page_length)


@frappe.whitelist(methods=["GET", "POST"])
def get_record(doctype: str, name: str) -> dict:
	"""One record for a setup form, with the custom fields its item type adds."""
	require_staff()
	return setup_ui.get_record(doctype, name)


@frappe.whitelist(methods=["POST"])
def save_record(doctype: str, data: str | dict, name: str | None = None) -> dict:
	"""Create or update a setup record; only the screen's fields are accepted."""
	require_staff()
	return {"name": setup_ui.save_record(doctype, _obj(data, _("Data")), name or None)}


@frappe.whitelist(methods=["GET", "POST"])
def form_options() -> dict:
	"""Select choices for the setup forms."""
	if not frappe.has_permission("Rental Type", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return setup_ui.options()


@frappe.whitelist(methods=["GET", "POST"])
def type_fields(doctype: str, rental_type: str | None = None, rental_item: str | None = None) -> list[dict]:
	"""Custom fields an item type adds to Rental Item or Rental Unit (for a new record's form)."""
	if doctype not in ("Rental Item", "Rental Unit") or not frappe.has_permission("Rental Type", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if rental_item and not rental_type:
		if not frappe.has_permission("Rental Item", "read", doc=rental_item):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		rental_type = frappe.db.get_value("Rental Item", rental_item, "rental_type")
	return setup_ui.custom_fields(doctype, rental_type)


@frappe.whitelist(methods=["POST"])
def import_csv(doctype: str, content: str, dry_run: int | bool = 0) -> dict:
	"""Import items, units or customers from CSV text. ``dry_run`` previews without saving."""
	from frappe_rental.services.setup import importer

	if doctype not in importer.DOCTYPES:
		frappe.throw(_("{0} cannot be imported").format(doctype))
	if not frappe.has_permission(doctype, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return importer.import_csv(doctype, content, dry_run=bool(int(dry_run or 0)))


def _mapping(mapping) -> dict | None:
	data = frappe.parse_json(mapping) if isinstance(mapping, str) and mapping else mapping
	if data in (None, ""):
		return None
	if not isinstance(data, dict) or not all(
		isinstance(k, str) and isinstance(v, str) for k, v in data.items()
	):
		frappe.throw(_("The column mapping is not valid"))
	return data


def _importable(doctype: str):
	from frappe_rental.services.setup import importer

	if doctype not in importer.DOCTYPES:
		frappe.throw(_("{0} cannot be imported").format(doctype))
	if not frappe.has_permission(doctype, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return importer


@frappe.whitelist(methods=["POST"])
def import_preview(doctype: str, content: str, mapping: str | dict | None = None) -> dict:
	"""Import wizard step: suggested column mapping, sample rows and a dry run (nothing is saved)."""
	return _importable(doctype).preview(doctype, content, _mapping(mapping))


@frappe.whitelist(methods=["POST"])
def import_mapped(doctype: str, content: str, mapping: str | dict) -> dict:
	"""Import the file with its columns renamed per ``mapping`` (file header to field name)."""
	return _importable(doctype).import_mapped(doctype, content, _mapping(mapping) or {})


@frappe.whitelist(methods=["GET", "POST"])
def import_template(doctype: str) -> str:
	from frappe_rental.services.setup import importer

	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return importer.template(doctype)


@frappe.whitelist(methods=["GET", "POST"])
def sample_data_preview() -> dict:
	"""How much sample data (wizard and demo items) exists, and which of it is already in use."""
	_wizard_permission()
	return sample_data.preview()


@frappe.whitelist(methods=["POST"])
def clear_sample_data() -> dict:
	"""Delete unused sample items, units and rate cards. Real data and used samples stay."""
	require_staff()
	return sample_data.clear()


@frappe.whitelist(methods=["POST"])
def reset_sample_data(kind: str) -> dict:
	"""Clear the sample data, then create the sample for a business type again."""
	_wizard_permission()
	return sample_data.reset(kind)
