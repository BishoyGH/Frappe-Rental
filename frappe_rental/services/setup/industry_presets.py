"""Industry presets: a catalogue of ready-made Rental Types for 150+ industries.

Each industry becomes a Rental Type (behaviour flags, custom attributes, handover checklist,
terminology), a deposit rule and a terms template built from a shared clause library. Installing is
idempotent and never overwrites a type the user already has, so edits survive a second install.

Engine v2 (F263): presets are language aware (`localized`: names, words, labels, checklist, clauses come from
`rental/presets/i18n.py`, English when missing), `preview` says what an install would create, `install`
takes a group (category), `uninstall` removes unused types and `update` adds what a newer preset has and the
installed type lacks. A type is matched to its preset by the `industry` key, never by its (translated) name.
"""

import json

import frappe
from frappe import _, scrub
from frappe.utils import flt

from frappe_rental.rental.presets import i18n, icons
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


def language(lang: str | None = None) -> str:
	"""A supported preset language for ``lang`` (session language by default), else English."""
	code = (lang or frappe.local.lang or "en").replace("_", "-").split("-")[0].lower()
	return code if code in i18n.LANGUAGES else "en"


def localized(preset: dict, lang: str | None = None) -> dict:
	"""A copy of ``preset`` with name, words, labels, checklist, clauses and deposit in ``lang``."""
	code = language(lang)
	out = json.loads(json.dumps(preset))  # plain data, so a deep copy is safe
	clause_rows = [(*data.CLAUSES[k][:2], data.CLAUSES[k][2], k) for k in preset["clauses"]]
	out["clause_rows"] = [{"title": t, "category": c, "body": b, "key": k} for t, c, b, k in clause_rows]
	out["label"] = preset["category"]
	out["terms_name"] = f"{preset['name']} terms"
	out["deposit_name"] = None
	if code == "en":
		return out
	tables = i18n.LANGUAGES[code]
	over = i18n.PRESETS.get(code, {}).get(preset["key"], {})
	t = out["type"]
	terms = json.loads(t["terminology"])
	terms["unit"] = over.get("unit") or tables["units"].get(terms["unit"], terms["unit"])
	terms["customer"] = over.get("customer") or tables["customers"].get(terms["customer"], terms["customer"])
	t["terminology"] = json.dumps(terms, ensure_ascii=False)
	out["name"] = t["type_name"] = over.get("name", preset["name"])
	out["label"] = tables["categories"].get(preset["category"], preset["category"])
	for f in t["custom_fields"]:
		f["label"] = tables["fields"].get(f["fieldname"], f["label"])
	for c in t["handover_checklist"]:
		c["check"] = tables["checks"].get(c["check"], c["check"])
	if "deposit" in over:
		out["deposit_percent"] = over["deposit"]
		t["requires_deposit"] = 1 if over["deposit"] else 0
	rows = []
	for _title, category, _body, key in clause_rows:
		title, body = tables["clauses"].get(key, (None, None))
		src = data.CLAUSES[key]
		rows.append({"title": title or src[0], "category": category, "body": body or src[2], "key": key})
	rows += [{"title": a, "category": b, "body": c, "key": None} for a, b, c in over.get("extra_clauses", [])]
	out["clause_rows"] = rows
	out["terms_name"] = tables["terms_suffix"].format(out["name"])
	out["deposit_name"] = tables["deposit_rule"].format(f"{out['deposit_percent']:g}")
	return out


def installed_by_key() -> dict[str, str]:
	"""Preset key -> name of the Rental Type installed for it (matched on the `industry` key)."""
	rows = frappe.get_all("Rental Type", fields=["name", "industry"], filters={"industry": ["is", "set"]})
	return {r.industry: r.name for r in rows}


def catalogue(category: str | None = None, search: str | None = None, lang: str | None = None) -> list[dict]:
	"""Summaries for the picker, with `installed` set from the database."""
	installed = installed_by_key()
	names = set(frappe.get_all("Rental Type", pluck="name"))
	needle = (search or "").strip().lower()
	rows = []
	for base in all_presets():
		if category and base["category"] != category:
			continue
		p = localized(base, lang)
		blob = f"{p['name']} {base['name']} {p['label']} {base['category']} {p['tags']}".lower()
		if needle and needle not in blob:
			continue
		t = p["type"]
		terms = json.loads(t["terminology"])
		rows.append(
			{
				"key": p["key"],
				"name": p["name"],
				"category": p["category"],
				"category_label": p["label"],
				"mode": t["mode"],
				"time_unit": t["time_unit"],
				"identification_mode": t["identification_mode"],
				"deposit_percent": p["deposit_percent"],
				"requires_contract": t.get("requires_contract", 0),
				"fields": [f["label"] for f in t["custom_fields"]],
				"checklist": [c["check"] for c in t["handover_checklist"]],
				"unit_word": terms["unit"],
				"customer_word": terms["customer"],
				"installed": p["key"] in installed or p["name"] in names,
				"icon": p["icon"],
				"blurb": blurb(p),
			}
		)
	return rows


def groups(lang: str | None = None) -> list[dict]:
	"""Categories with their name in ``lang``, icon, preset count and installed count (the wizard's pick list)."""
	code = language(lang)
	names = i18n.LANGUAGES.get(code, {}).get("categories", {})
	installed = installed_by_key()
	out = []
	for category in categories():
		keys = [key_for(r[0]) for r in data.INDUSTRIES if r[1] == category]
		out.append(
			{
				"category": category,
				"label": names.get(category, category),
				"icon": icons.icon_for(category, ""),
				"count": len(keys),
				"installed": sum(1 for k in keys if k in installed),
			}
		)
	return out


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
	clauses = preset.get("clause_rows") or preset["clauses"]
	if clauses:
		lines.append(_("Terms and conditions made of {0} ready clauses.").format(len(clauses)))
	return lines


def categories() -> list[str]:
	return sorted({row[1] for row in data.INDUSTRIES})


def resolve(keys: list[str] | None, category: str | None = None) -> list[dict]:
	"""Presets for the given keys (all when None), limited to a category. Unknown keys are an error."""
	presets = all_presets()
	if keys is not None:
		by_key = {p["key"]: p for p in presets}
		missing = [k for k in keys if k not in by_key]
		if missing:
			frappe.throw(_("Unknown industry preset: {0}").format(", ".join(missing)))
		presets = [by_key[k] for k in dict.fromkeys(keys)]
	return [p for p in presets if not category or p["category"] == category]


def preview(keys: list[str] | None = None, category: str | None = None, lang: str | None = None) -> dict:
	"""What installing would create, without creating anything. Presets already installed are listed as kept."""
	installed = installed_by_key()
	names = set(frappe.get_all("Rental Type", pluck="name"))
	rows, totals = [], {"types": 0, "clauses": 0, "fields": 0, "checklist": 0, "skipped": 0}
	for base in resolve(keys, category):
		p = localized(base, lang)
		skip = base["key"] in installed or p["name"] in names
		t = p["type"]
		rows.append(
			{
				"key": p["key"],
				"name": p["name"],
				"icon": p["icon"],
				"status": "installed" if skip else "new",
				"deposit_percent": p["deposit_percent"],
				"fields": [f["label"] for f in t["custom_fields"]],
				"checklist": [c["check"] for c in t["handover_checklist"]],
				"clauses": [c["title"] for c in p["clause_rows"]],
				"terms_template": p["terms_name"] if p["clause_rows"] else None,
				"blurb": blurb(p),
			}
		)
		if skip:
			totals["skipped"] += 1
			continue
		totals["types"] += 1
		totals["clauses"] += len(p["clause_rows"])
		totals["fields"] += len(t["custom_fields"])
		totals["checklist"] += len(t["handover_checklist"])
	return {"presets": rows, "totals": totals}


def install(
	keys: list[str] | None = None,
	category: str | None = None,
	lang: str | None = None,
	sample_prices: bool = False,
) -> list[str]:
	"""Install presets by key (all when None), optionally one category, in ``lang``. Returns type names created.

	A preset already installed (by key, or a type with the same name) is skipped, so a second run changes
	nothing. ``sample_prices`` also creates one "Sample" item with an indicative rate per new type.
	"""
	created = []
	installed = installed_by_key()
	for base in resolve(keys, category):
		p = localized(base, lang)
		if base["key"] in installed or frappe.db.exists("Rental Type", p["name"]):
			continue
		type_doc = dict(p["type"])
		if p["deposit_percent"]:
			type_doc["deposit_rule"] = _deposit_rule(p["deposit_percent"], p["deposit_name"])
		# bundled data, installed by a Rental Admin through a permission-checked API
		frappe.get_doc({"doctype": "Rental Type", **type_doc}).insert(ignore_permissions=True)
		_terms_template(p)
		created.append(p["name"])
		if sample_prices:
			_sample_item(p, language(lang))
	return created


def uninstall(keys: list[str] | None = None, category: str | None = None) -> dict:
	"""Remove installed types (and their terms template) that nothing uses. Returns removed and kept (with why).

	A type with items, bookings, contracts or anything else linked stays. Clauses and deposit rules are shared
	between presets and stay too. Running it twice removes nothing more.
	"""
	installed = installed_by_key()
	out = {"removed": [], "kept": []}
	for base in resolve(keys, category):
		name = installed.get(base["key"])
		if not name:
			continue
		if frappe.db.exists("Rental Item", {"rental_type": name}):
			out["kept"].append({"name": name, "reason": _("It has rental items")})
			continue
		frappe.db.savepoint("rental_preset_uninstall")
		try:
			for template in frappe.get_all(
				"Rental Terms Template", filters={"rental_type": name}, pluck="name"
			):
				frappe.delete_doc("Rental Terms Template", template, ignore_permissions=True)  # bundled data
			frappe.delete_doc("Rental Type", name, ignore_permissions=True)  # permission checked by the API
			out["removed"].append(name)
		except frappe.LinkExistsError:
			frappe.db.rollback(save_point="rental_preset_uninstall")
			out["kept"].append({"name": name, "reason": _("Other records use it")})
	return out


def update(keys: list[str] | None = None, category: str | None = None, lang: str | None = None) -> dict:
	"""Add what the current preset has and the installed type lacks: details, checklist lines, clauses.

	Nothing is overwritten or removed, so edits survive. Returns, per type, what was added; types that are
	already complete are left out, so a second run returns an empty result.
	"""
	installed = installed_by_key()
	out = {}
	for base in resolve(keys, category):
		name = installed.get(base["key"])
		if not name:
			continue
		p = localized(base, lang)
		doc = frappe.get_doc("Rental Type", name)
		added = []
		have = {(f.applies_to, f.fieldname) for f in doc.custom_fields}
		for f in p["type"]["custom_fields"]:
			if (f["applies_to"], f["fieldname"]) not in have:
				doc.append("custom_fields", f)
				added.append(f["label"])
		have_checks = {(c.applies_to, _canon(c.check)) for c in doc.handover_checklist}
		for c in p["type"]["handover_checklist"]:
			if (c["applies_to"], _canon(c["check"])) not in have_checks:
				doc.append("handover_checklist", c)
				added.append(c["check"])
		if added:
			doc.save(ignore_permissions=True)  # bundled data
		added += _top_up_terms(name, p)
		if added:
			out[name] = added
	return out


_AR_TO_EN = {v: k for k, v in i18n.AR_CHECKS.items()}


def _canon(text: str) -> str:
	"""A checklist line in its English source form, so a translated copy counts as the same line."""
	return _AR_TO_EN.get(text, text)


def _clause_key(title: str | None) -> str | None:
	"""The shared clause key for a clause title in any language (the title itself when it is a local clause)."""
	for key, (en, _c, _b) in data.CLAUSES.items():
		if title in (en, i18n.AR_CLAUSES[key][0]):
			return key
	return title


def _top_up_terms(type_name: str, p: dict) -> list[str]:
	if not p["clause_rows"]:
		return []
	template = frappe.db.get_value("Rental Terms Template", {"rental_type": type_name})
	if not template:
		_terms_template(p, type_name)
		return [p["terms_name"]]
	doc = frappe.get_doc("Rental Terms Template", template)
	have = {_clause_key(frappe.db.get_value("Rental Clause", c.clause, "title")) for c in doc.clauses}
	added = []
	for row in p["clause_rows"]:
		if (row["key"] or row["title"]) not in have:
			clause = _clause(row)
			doc.append("clauses", {"clause": clause})
			added.append(row["title"])
	if added:
		doc.save(ignore_permissions=True)  # bundled data
	return added


def _deposit_rule(percent: float, name: str | None = None) -> str:
	name = name or f"Deposit {percent:g}%"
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


def _clause(row: dict) -> str:
	name = frappe.db.get_value("Rental Clause", {"title": row["title"], "category": row["category"]})
	if name:
		return name
	return (
		frappe.get_doc(
			{
				"doctype": "Rental Clause",
				"title": row["title"],
				"category": row["category"],
				"body": row["body"],
			}
		)
		.insert(ignore_permissions=True)  # bundled data
		.name
	)


def _terms_template(preset: dict, type_name: str | None = None) -> None:
	name = preset["terms_name"]
	if frappe.db.exists("Rental Terms Template", name) or not preset["clause_rows"]:
		return
	frappe.get_doc(
		{
			"doctype": "Rental Terms Template",
			"template_name": name,
			"rental_type": type_name or preset["name"],
			"is_active": 1,
			"clauses": [{"clause": _clause(row)} for row in preset["clause_rows"]],
		}
	).insert(ignore_permissions=True)  # bundled data


# Indicative starting rates in EGP per time unit, for the optional sample item. Real prices vary a lot.
SAMPLE_RATES = {"Hour": 150, "Day": 800, "Week": 3000, "Month": 6000, "Night": 1500, "Use": 300}
SAMPLE_PREFIX = {"en": "Sample", "ar": "نموذج"}


def _sample_item(preset: dict, lang: str) -> None:
	"""One sample item with a rate card for a type just installed. Cleared by the sample data tools (F213)."""
	from frappe_rental.services.core.booking import TYPE_UNIT_TO_PRICING
	from frappe_rental.services.setup import wizard

	t = preset["type"]
	company = wizard._company()
	currency = frappe.db.get_value("Company", company, "default_currency")
	location = _("Main location")
	if not frappe.db.exists("Rental Location", location):
		frappe.get_doc({"doctype": "Rental Location", "location_name": location, "company": company}).insert(
			ignore_permissions=True
		)  # first-run bootstrap
	unit = TYPE_UNIT_TO_PRICING.get(t["time_unit"], t["time_unit"])
	item_name = f"{SAMPLE_PREFIX[lang]} {preset['name']}"
	card = f"{item_name} {unit}"
	if not frappe.db.exists("Rental Rate Card", card):
		frappe.get_doc(
			{
				"doctype": "Rental Rate Card",
				"card_name": card,
				"currency": currency,
				"rates": [{"time_unit": unit, "rate": flt(SAMPLE_RATES.get(t["time_unit"], 500))}],
			}
		).insert(ignore_permissions=True)  # sample data
	if not frappe.db.exists("Rental Item", {"item_name": item_name}):
		frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": item_name,
				"rental_type": t["type_name"],
				"rate_card": card,
				"location": location,
			}
		).insert(ignore_permissions=True)  # sample data
