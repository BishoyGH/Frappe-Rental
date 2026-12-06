"""Industry presets: a catalogue of ready-made Rental Types for 150+ industries.

Each industry becomes a Rental Type (behaviour flags, custom attributes, handover checklist,
terminology), a deposit rule and a terms template built from a shared clause library. Installing is
idempotent and never overwrites a type the user already has, so edits survive a second install.
"""

import json

import frappe
from frappe import _, scrub

from frappe_rental.rental.presets import icons
from frappe_rental.rental.presets import industries as data

FLAG_FIELDS = {
	"contract": "requires_contract",
	"hold": "requires_hold",
	"checkin": "requires_checkin",
	"inspection": "requires_return_inspection",
	"housekeeping": "housekeeping_task",
	"allow_quantity": "allow_quantity",
}
DEFAULT_TERMS = {"unit": "Item", "customer": "Customer", "period": None}


def key_for(name: str) -> str:
	return scrub(name)


def build(row: tuple) -> dict:
	"""Plain-data description of one industry: the Rental Type values plus deposit, clauses, terms."""
	name, category, archetype, field_keys, options = row
	arch = data.ARCHETYPES[archetype]
	time_unit = options.get("time_unit", arch["time_unit"])
	deposit = options.get("deposit", arch.get("deposit", 0))
	type_doc = {
		"type_name": name,
		"mode": arch["mode"],
		"time_unit": time_unit,
		"identification_mode": arch["identification_mode"],
		"requires_deposit": 1 if deposit else 0,
		"industry": key_for(name),
		"category": category,
		"terminology": json.dumps(
			{
				"unit": options.get("unit", DEFAULT_TERMS["unit"]),
				"customer": options.get("customer", DEFAULT_TERMS["customer"]),
				"period": time_unit,
			}
		),
		"custom_fields": [
			{
				"applies_to": "Rental Item",
				"fieldname": key,
				"label": data.FIELDS[key][0],
				"fieldtype": data.FIELDS[key][1],
				"options": data.FIELDS[key][2],
			}
			for key in field_keys
		],
		"handover_checklist": [
			{"check": text, "applies_to": when}
			for text, when in list(arch.get("checks", [])) + list(options.get("checks", []))
		],
	}
	for key, fieldname in FLAG_FIELDS.items():
		if arch.get(key):
			type_doc[fieldname] = 1
	for key in ("min_duration", "max_duration", "buffer_before", "buffer_after"):
		if key in options or key in arch:
			type_doc[key] = options.get(key, arch.get(key))
	meter = options.get("meter_unit", arch.get("meter_unit"))
	if meter:
		type_doc["meter_unit"] = meter
	return {
		"key": key_for(name),
		"name": name,
		"category": category,
		"archetype": archetype,
		"deposit_percent": deposit,
		"clauses": list(arch.get("clauses", [])),
		"tags": options.get("tags", ""),
		"icon": icons.icon_for(category, archetype, options.get("icon")),
		"type": type_doc,
	}


def all_presets() -> list[dict]:
	return [build(row) for row in data.INDUSTRIES]


def catalogue(category: str | None = None, search: str | None = None) -> list[dict]:
	"""Summaries for the picker, with `installed` set from the database."""
	installed = set(frappe.get_all("Rental Type", pluck="name"))
	needle = (search or "").strip().lower()
	rows = []
	for p in all_presets():
		if category and p["category"] != category:
			continue
		blob = f"{p['name']} {p['category']} {p['tags']}".lower()
		if needle and needle not in blob:
			continue
		t = p["type"]
		terms = json.loads(t["terminology"])
		rows.append(
			{
				"key": p["key"],
				"name": p["name"],
				"category": p["category"],
				"mode": t["mode"],
				"time_unit": t["time_unit"],
				"identification_mode": t["identification_mode"],
				"deposit_percent": p["deposit_percent"],
				"requires_contract": t.get("requires_contract", 0),
				"fields": [f["label"] for f in t["custom_fields"]],
				"checklist": [c["check"] for c in t["handover_checklist"]],
				"unit_word": terms["unit"],
				"customer_word": terms["customer"],
				"installed": p["name"] in installed,
				"icon": p["icon"],
				"blurb": blurb(p),
			}
		)
	return rows


def _unit_word(unit: str) -> str:
	words = {
		"Hour": _("hour"),
		"Day": _("day"),
		"Week": _("week"),
		"Month": _("month"),
		"Night": _("night"),
		"Use": _("use"),
	}
	return words.get(unit, unit.lower())


def blurb(preset: dict) -> list[str]:
	"""Short plain-language lines saying what installing this preset creates, in the user's language (F264)."""
	t = preset["type"]
	lines = [
		_("Items you hand over and take back.") if t["mode"] == "Resource" else _("A service you deliver."),
		_("Priced per {0}.").format(_unit_word(t["time_unit"])),
	]
	if preset["deposit_percent"]:
		lines.append(_("Deposit of {0}% taken at booking.").format(f"{preset['deposit_percent']:g}"))
	else:
		lines.append(_("No deposit."))
	if t.get("requires_contract"):
		lines.append(_("A contract is required."))
	if t["custom_fields"]:
		lines.append(_("{0} extra details on each item.").format(len(t["custom_fields"])))
	if t["handover_checklist"]:
		lines.append(_("A handover checklist of {0} steps.").format(len(t["handover_checklist"])))
	if preset["clauses"]:
		lines.append(_("Terms and conditions made of {0} ready clauses.").format(len(preset["clauses"])))
	return lines


def categories() -> list[str]:
	return sorted({row[1] for row in data.INDUSTRIES})


def resolve(keys: list[str] | None) -> list[dict]:
	"""Presets for the given keys (all when None). Unknown keys are an error, not silently skipped."""
	presets = all_presets()
	if keys is None:
		return presets
	by_key = {p["key"]: p for p in presets}
	missing = [k for k in keys if k not in by_key]
	if missing:
		frappe.throw(_("Unknown industry preset: {0}").format(", ".join(missing)))
	return [by_key[k] for k in dict.fromkeys(keys)]


def install(keys: list[str] | None = None, category: str | None = None) -> list[str]:
	"""Install presets by key (all when None), optionally limited to one category. Returns type names created."""
	created = []
	for preset in resolve(keys):
		if category and preset["category"] != category:
			continue
		if frappe.db.exists("Rental Type", preset["name"]):
			continue
		type_doc = dict(preset["type"])
		if preset["deposit_percent"]:
			type_doc["deposit_rule"] = _deposit_rule(preset["deposit_percent"])
		# bundled data, installed by a Rental Admin through a permission-checked API
		frappe.get_doc({"doctype": "Rental Type", **type_doc}).insert(ignore_permissions=True)
		_terms_template(preset)
		created.append(preset["name"])
	return created


def _deposit_rule(percent: float) -> str:
	name = f"Deposit {percent:g}%"
	if not frappe.db.exists("Rental Deposit Rule", name):
		frappe.get_doc(
			{
				"doctype": "Rental Deposit Rule",
				"rule_name": name,
				"deposit_type": "Percent",
				"percent": percent,
				"refundable": 1,
			}
		).insert(ignore_permissions=True)  # bundled data
	return name


def _clause(key: str) -> str:
	title, category, body = data.CLAUSES[key]
	name = frappe.db.get_value("Rental Clause", {"title": title, "category": category})
	if name:
		return name
	return (
		frappe.get_doc({"doctype": "Rental Clause", "title": title, "category": category, "body": body})
		.insert(ignore_permissions=True)  # bundled data
		.name
	)


def _terms_template(preset: dict) -> None:
	name = f"{preset['name']} terms"
	if frappe.db.exists("Rental Terms Template", name) or not preset["clauses"]:
		return
	frappe.get_doc(
		{
			"doctype": "Rental Terms Template",
			"template_name": name,
			"rental_type": preset["name"],
			"is_active": 1,
			"clauses": [{"clause": _clause(key)} for key in preset["clauses"]],
		}
	).insert(ignore_permissions=True)  # bundled data
