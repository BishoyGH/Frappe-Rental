"""Starter setups: small JSON files that create ready-made Rental Types (R024).

Files live in ``rental_setup/starters``. Importing is idempotent: a type that already exists is
never changed. Nothing is hard-coded here, so a new niche is a new file.
"""

import json
from pathlib import Path

import frappe
from frappe import _

STARTER_DIR = Path(frappe.get_app_path("frappe_rental", "rental_setup", "starters"))


def _read(name: str) -> dict:
	path = STARTER_DIR / f"{name}.json"
	if not path.resolve().is_relative_to(STARTER_DIR.resolve()) or not path.is_file():
		frappe.throw(_("Unknown starter setup: {0}").format(name))
	return json.loads(path.read_text(encoding="utf-8"))


def list_starters() -> list[dict]:
	files = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(STARTER_DIR.glob("*.json"))}
	return [{"name": n, "title": _(d["title"])} for n, d in files.items() if not d.get("hidden")]


@frappe.whitelist()
def get_starters() -> list[dict]:
	frappe.has_permission("Rental Type", "create", throw=True)
	return list_starters()


@frappe.whitelist()
def import_starter(name: str) -> list[str]:
	"""Create the Rental Types of one starter file. Returns the names created now."""
	frappe.has_permission("Rental Type", "create", throw=True)
	created = []
	for row in _read(str(name))["rental_types"]:
		if frappe.db.exists("Rental Type", row["type_name"]):
			continue
		frappe.get_doc({"doctype": "Rental Type", **row}).insert()
		created.append(row["type_name"])
	return created
