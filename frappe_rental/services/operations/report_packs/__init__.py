"""Report packs (F284, F291 to F294): ready-made reports and dashboard cards for each kind of business.

A *pack* is a named list of reports and KPI cards. Which packs show follows what is installed:

- ``core`` is always on: revenue, receivables, overdue and top customers for the whole business.
- ``guarding``, ``cleaning`` and ``machines`` switch on when one of their industry presets is installed or
  their data exists (posts, cleaning sites, meters).
- ``vehicles``, ``equipment``, ``halls``, ``housing`` and ``services`` switch on when a Rental Type installed from
  a preset of that archetype group exists (tools are part of ``equipment``). They carry the same four business
  reports and four cards, limited to those types, plus one or two reports of their own, so every installed
  preset has at least utilisation, revenue, overdue and customer reports.

Uninstalling the presets (F263) hides the pack again; nothing is deleted. Each report names the DocType the
caller must be allowed to read. A report is a function returning rows, with a fixed column list, so the same
result feeds the screen, the CSV export and the API. Saved filters are kept per user in the user's defaults.
"""

import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate

from frappe_rental.rental.presets import industries as data
from frappe_rental.services.operations.report_packs.registry import (
	CORE,
	FILTERS_KEY,
	GROUPS,
	KPIS,
	MAX_DAYS,
	REPORTS,
	SPECIAL,
	report,  # noqa: F401  (re-exported for callers)
)
from frappe_rental.services.setup import industry_presets


# ---------------------------------------------------------------- which packs show
def _archetypes() -> dict[str, str]:
	return {industry_presets.key_for(r[0]): r[2] for r in data.INDUSTRIES}


def group_types(group: str) -> list[str]:
	"""Rental Types installed from a preset of the group's archetypes."""
	arch = _archetypes()
	wanted = GROUPS[group]["archetypes"]
	return sorted(
		name for key, name in industry_presets.installed_by_key().items() if arch.get(key) in wanted
	)


def _special_on(pack: str) -> bool:
	spec = SPECIAL[pack]
	installed = industry_presets.installed_by_key()
	if any(k in installed for k in spec["presets"]):
		return True
	return bool(frappe.db.count(spec["data"]))


def turned_off() -> set[str]:
	"""Packs a manager hid in Settings (F323). The core pack cannot be hidden."""
	raw = frappe.db.get_single_value("Rental Settings", "report_packs_off") or ""
	return {p.strip() for p in raw.replace(",", "\n").splitlines() if p.strip()} - {"core"}


def all_packs() -> list[str]:
	return ["core", *SPECIAL, *GROUPS]


def enabled_packs() -> list[str]:
	out = ["core"]
	out += [p for p in SPECIAL if _special_on(p)]
	out += [g for g in GROUPS if group_types(g)]
	off = turned_off()
	return [p for p in out if p not in off]


def pack_info(pack: str) -> dict:
	spec = CORE if pack == "core" else SPECIAL.get(pack) or GROUPS[pack]
	return {"key": pack, "label": _(spec["label"]), "icon": spec["icon"]}


def _scope(pack: str) -> list[str] | None:
	"""Rental Types a generic pack is limited to (None = all of them)."""
	if pack in GROUPS:
		return group_types(pack) or ["\u0000"]
	return None


# ---------------------------------------------------------------- catalogue and run
def catalogue(user: str | None = None) -> list[dict]:
	"""Enabled packs with the reports and cards the user may read."""
	out = []
	for pack in enabled_packs():
		reps = [
			{"key": r["key"], "label": _(r["label"]), "columns": _cols(r), "params": r.get("params", "dates")}
			for r in REPORTS.values()
			if r["pack"] == pack and frappe.has_permission(r["doctype"], "read", user=user)
		]
		cards = [
			{"key": k["key"], "label": _(k["label"]), "kind": k["kind"]}
			for k in KPIS.values()
			if k["pack"] == pack and frappe.has_permission(k["doctype"], "read", user=user)
		]
		if reps or cards:
			out.append({**pack_info(pack), "reports": reps, "cards": cards})
	return out


def _cols(r: dict) -> list[dict]:
	return [{**c, "label": _(c["label"])} for c in r["columns"]]


def _need(key: str, table: dict) -> dict:
	item = table.get(key)
	if not item:
		frappe.throw(_("Unknown report {0}").format(key))
	if item["pack"] not in enabled_packs():
		frappe.throw(_("This report is not switched on for your industries"))
	if not frappe.has_permission(item["doctype"], "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return item


def dates(from_date=None, to_date=None) -> tuple:
	end = getdate(to_date or nowdate())
	start = getdate(from_date) if from_date else add_days(end, -29)
	if start > end:
		frappe.throw(_("The start date must not be after the end date"))
	if (end - start).days > MAX_DAYS:
		frappe.throw(_("Choose a period of at most {0} days").format(MAX_DAYS))
	return start, end


def run(key: str, from_date=None, to_date=None) -> dict:
	r = _need(key, REPORTS)
	start, end = dates(from_date, to_date)
	rows = r["fn"](_scope(r["pack"]), start, end)
	return {
		"key": key,
		"label": _(r["label"]),
		"from_date": start,
		"to_date": end,
		"columns": _cols(r),
		"rows": rows,
	}


def export_csv(key: str, from_date=None, to_date=None) -> str:
	import csv
	import io

	res = run(key, from_date, to_date)
	buf = io.StringIO()
	w = csv.writer(buf)
	w.writerow([c["label"] for c in res["columns"]])
	for row in res["rows"]:
		w.writerow(["" if row.get(c["key"]) is None else row.get(c["key"]) for c in res["columns"]])
	return buf.getvalue()


def cards(pack: str) -> list[dict]:
	"""Values of the pack's dashboard cards (cards the user may not read are left out)."""
	if pack not in enabled_packs():
		frappe.throw(_("This pack is not switched on for your industries"))
	out = []
	for k in KPIS.values():
		if k["pack"] != pack or not frappe.has_permission(k["doctype"], "read"):
			continue
		value = k["fn"](_scope(pack))
		out.append({"key": k["key"], "label": _(k["label"]), "kind": k["kind"], "value": value})
	return out


# ---------------------------------------------------------------- saved filters (per user)
def saved_filters(user: str | None = None) -> dict:
	user = user or frappe.session.user
	try:
		stored = json.loads(frappe.db.get_default(FILTERS_KEY, parent=user) or "{}")
	except ValueError:
		stored = {}
	return stored if isinstance(stored, dict) else {}


def save_filters(key: str, from_date=None, to_date=None, days: int | None = None) -> dict:
	"""Remember a report's period: either the last ``days`` days (moves with today) or fixed dates."""
	_need(key, REPORTS)
	entry: dict = {}
	if days:
		entry["days"] = max(1, min(cint(days), MAX_DAYS))
	else:
		start, end = dates(from_date, to_date)
		entry = {"from_date": str(start), "to_date": str(end)}
	allf = saved_filters()
	allf[key] = entry
	frappe.defaults.set_user_default(FILTERS_KEY, json.dumps(allf), user=frappe.session.user)
	return allf


def clear_filters(key: str) -> dict:
	allf = saved_filters()
	allf.pop(key, None)
	frappe.defaults.set_user_default(FILTERS_KEY, json.dumps(allf), user=frappe.session.user)
	return allf


def resolve_filters(key: str, user: str | None = None) -> dict:
	"""The saved period of a report as dates (``days`` is counted back from today), or an empty dict."""
	entry = saved_filters(user).get(key)
	if not entry:
		return {}
	if entry.get("days"):
		end = getdate(nowdate())
		return {"from_date": add_days(end, 1 - cint(entry["days"])), "to_date": end}
	return {"from_date": getdate(entry["from_date"]), "to_date": getdate(entry["to_date"])}


# Importing the pack modules registers their reports and cards, in this order.
from frappe_rental.services.operations.report_packs import (  # noqa: E402
	business,  # noqa: F401
	cleaning,  # noqa: F401
	guarding,  # noqa: F401
	machines,  # noqa: F401
)
