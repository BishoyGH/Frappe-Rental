"""CSV import for rental items, units and customers (T53).

The first row is the header. Columns are field names from the setup screens (``setup_ui.SCREENS``), the
custom fields the row's Rental Type defines, and, for units, ``id:<type>`` columns that fill the unit's
external identifiers (``id:rfid``, ``id:gps``...). Unknown columns are rejected before any row is written.

A row updates an existing record when it names one (``name`` column) or matches its natural key:
items by ``item_name``; units by ``barcode``, then ``serial_no``, then ``unit_name`` within the item;
customers by ``customer_name``. Otherwise it creates one. ``rental_item`` accepts the item's ID or its name.

Each row runs in its own savepoint, so one bad row is reported and skipped and the rest still import.
Normal doctype permissions and validation apply. Importing the same file twice changes nothing new.
"""

import csv
import difflib
import io
import re

import frappe
from frappe import _

from frappe_rental.services.setup import setup_ui

DOCTYPES = ("Rental Item", "Rental Unit", "Customer")
ID_PREFIX = "id:"
MAX_ROWS = 5000


def parse(content: str) -> list[dict]:
	reader = csv.DictReader(io.StringIO(content.lstrip("﻿")))
	if not reader.fieldnames:
		frappe.throw(_("The file is empty"))
	rows = []
	for row in reader:
		clean = {(k or "").strip(): (v or "").strip() for k, v in row.items() if k}
		if any(clean.values()):
			rows.append(clean)
	if len(rows) > MAX_ROWS:
		frappe.throw(_("At most {0} rows can be imported at once").format(MAX_ROWS))
	return rows


def _all_custom_fields(doctype: str) -> set[str]:
	return set(
		frappe.get_all(
			"Rental Type Custom Field",
			filters={"parenttype": "Rental Type", "applies_to": doctype},
			pluck="fieldname",
		)
	)


def check_columns(doctype: str, columns) -> None:
	screen = setup_ui.SCREENS[doctype]
	allowed = set(screen["fields"]) | {"name"} | _all_custom_fields(doctype)
	unknown = [
		c for c in columns if c not in allowed and not (doctype == "Rental Unit" and c.startswith(ID_PREFIX))
	]
	if unknown:
		frappe.throw(_("Unknown columns: {0}").format(", ".join(sorted(unknown))))


def _resolve_item(value: str) -> str:
	if frappe.db.exists("Rental Item", value):
		return value
	name = frappe.db.get_value("Rental Item", {"item_name": value})
	if not name:
		frappe.throw(_("Rental Item {0} not found").format(value))
	return name


def find_existing(doctype: str, row: dict) -> str | None:
	if row.get("name"):
		if not frappe.db.exists(doctype, row["name"]):
			frappe.throw(_("{0} {1} not found").format(_(doctype), row["name"]))
		return row["name"]
	if doctype == "Rental Item" and row.get("item_name"):
		return frappe.db.get_value("Rental Item", {"item_name": row["item_name"]})
	if doctype == "Customer" and row.get("customer_name"):
		return frappe.db.get_value("Customer", {"customer_name": row["customer_name"]})
	if doctype == "Rental Unit":
		for key in ("barcode", "serial_no"):
			if row.get(key):
				found = frappe.db.get_value("Rental Unit", {key: row[key]})
				if found:
					return found
		if row.get("unit_name") and row.get("rental_item"):
			return frappe.db.get_value(
				"Rental Unit", {"unit_name": row["unit_name"], "rental_item": row["rental_item"]}
			)
	return None


def _values(doctype: str, row: dict) -> tuple[dict, dict]:
	"""Split a row into field values and external identifiers. Empty cells leave a field unchanged."""
	values, ids = {}, {}
	for key, value in row.items():
		if key == "name" or value == "":
			continue
		if key.startswith(ID_PREFIX):
			ids[key[len(ID_PREFIX) :].strip()] = value
		else:
			values[key] = value
	return values, ids


def import_row(doctype: str, row: dict) -> tuple[str, str]:
	"""Create or update one record. Returns (name, "created" | "updated" | "unchanged")."""
	if row.get("rental_item"):
		row = {**row, "rental_item": _resolve_item(row["rental_item"])}
	values, ids = _values(doctype, row)
	name = find_existing(doctype, row)
	if name:
		doc = frappe.get_doc(doctype, name)
		if not frappe.has_permission(doctype, "write", doc):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
	else:
		if not frappe.has_permission(doctype, "create"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		doc = frappe.new_doc(doctype)
		if doctype == "Customer":
			values.setdefault("customer_type", "Individual")
			values.setdefault("customer_group", setup_ui._first_leaf("Customer Group"))
			values.setdefault("territory", setup_ui._first_leaf("Territory"))
	changed = False
	for key, value in values.items():
		if str(doc.get(key) if doc.get(key) is not None else "") != value:
			doc.set(key, value)
			changed = True
	for id_type, id_value in ids.items():
		existing = next((r for r in doc.get("external_ids") or [] if r.id_type == id_type), None)
		if existing and existing.id_value != id_value:
			existing.id_value = id_value
			changed = True
		elif not existing:
			doc.append("external_ids", {"id_type": id_type, "id_value": id_value})
			changed = True
	if not name:
		doc.insert()
		return doc.name, "created"
	if changed:
		doc.save()
		return doc.name, "updated"
	return doc.name, "unchanged"


def import_csv(doctype: str, content: str, dry_run: bool = False) -> dict:
	"""Import ``content`` into ``doctype``. With ``dry_run`` every change is rolled back (a preview)."""
	if doctype not in DOCTYPES:
		frappe.throw(_("{0} cannot be imported").format(doctype))
	rows = parse(content)
	check_columns(doctype, rows[0].keys() if rows else [])
	out = {"created": [], "updated": [], "unchanged": [], "errors": []}
	if dry_run:
		frappe.db.savepoint("rental_import_preview")
	for idx, row in enumerate(rows, start=2):  # row 1 is the header
		frappe.db.savepoint("rental_import")
		try:
			name, result = import_row(doctype, row)
			out[result].append(name)
		except Exception as e:
			frappe.db.rollback(save_point="rental_import")
			frappe.clear_messages()
			out["errors"].append({"row": idx, "error": frappe.utils.strip_html(str(e)) or type(e).__name__})
	if dry_run:
		frappe.db.rollback(save_point="rental_import_preview")
	return out


def template(doctype: str) -> str:
	"""A header-only CSV with the writable columns for ``doctype``."""
	if doctype not in DOCTYPES:
		frappe.throw(_("{0} cannot be imported").format(doctype))
	cols = list(setup_ui.SCREENS[doctype]["fields"])
	if doctype == "Rental Unit":
		cols.append(ID_PREFIX + "rfid")
	buf = io.StringIO()
	csv.writer(buf).writerow(cols)
	return buf.getvalue()


# --- Import wizard (F214): map the file's own headers to our columns, preview, then import ---------------------


def _norm(text: str) -> str:
	return re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")


def target_columns(doctype: str) -> list[dict]:
	"""Columns a file can be mapped to: ``{"fieldname", "label"}``."""
	if doctype not in DOCTYPES:
		frappe.throw(_("{0} cannot be imported").format(doctype))
	meta = frappe.get_meta(doctype)
	names = [*setup_ui.SCREENS[doctype]["fields"], *sorted(_all_custom_fields(doctype))]
	if doctype == "Rental Unit":
		names.append(ID_PREFIX + "rfid")
	return [
		{"fieldname": n, "label": (meta.get_label(n) if meta.has_field(n) else n)}
		for n in dict.fromkeys(names)
	]


def suggest_mapping(doctype: str, headers) -> dict:
	"""Best target column per file header: exact name, then label, then a close spelling. Each target is used once;
	headers with no good match map to ``""`` (skipped)."""
	targets = target_columns(doctype)
	by_name = {_norm(t["fieldname"]): t["fieldname"] for t in targets}
	by_label = {_norm(t["label"]): t["fieldname"] for t in targets}
	taken: set[str] = set()
	out: dict[str, str] = {}
	for header in headers:
		key = _norm(header)
		hit = by_name.get(key) or by_label.get(key)
		if not hit:  # a single word of a field name: "type" for rental_type, "rate" for rate_card (only if unambiguous)
			core = set(
				setup_ui.SCREENS[doctype]["fields"]
			)  # the app's own columns win over a type's custom ones
			for pool in (core, set(by_name.values())):
				words = [f for f in pool if key and key in f.split("_") and f not in taken]
				if len(words) == 1:
					hit = words[0]
					break
		if not hit:
			close = difflib.get_close_matches(key, [*by_name, *by_label], n=1, cutoff=0.75)
			hit = (by_name.get(close[0]) or by_label.get(close[0])) if close else None
		if hit and hit not in taken:
			taken.add(hit)
			out[header] = hit
		else:
			out[header] = ""
	return out


def apply_mapping(content: str, mapping: dict) -> str:
	"""Rewrite the file with its headers renamed per ``mapping``; headers mapped to ``""`` are dropped."""
	rows = parse(content)
	headers = list(rows[0].keys()) if rows else []
	used = [v for h, v in mapping.items() if h in headers and v]
	if len(used) != len(set(used)):
		frappe.throw(_("Two columns of the file map to the same field"))
	keep = [h for h in headers if mapping.get(h)]
	if not keep:
		frappe.throw(_("Map at least one column"))
	buf = io.StringIO()
	writer = csv.writer(buf)
	writer.writerow([mapping[h] for h in keep])
	for row in rows:
		writer.writerow([row.get(h, "") for h in keep])
	return buf.getvalue()


def preview(doctype: str, content: str, mapping: dict | None = None) -> dict:
	"""Headers, suggested (or given) mapping, a few sample rows and a dry run of the mapped file."""
	rows = parse(content)
	headers = list(rows[0].keys()) if rows else []
	mapping = mapping if mapping is not None else suggest_mapping(doctype, headers)
	out = {
		"headers": headers,
		"mapping": {h: mapping.get(h, "") for h in headers},
		"targets": target_columns(doctype),
		"sample": rows[:5],
		"row_count": len(rows),
		"result": None,
		"error": None,
	}
	try:
		out["result"] = import_csv(doctype, apply_mapping(content, out["mapping"]), dry_run=True)
	except frappe.ValidationError as e:
		frappe.clear_messages()
		out["error"] = frappe.utils.strip_html(str(e))
	return out


def import_mapped(doctype: str, content: str, mapping: dict) -> dict:
	return import_csv(doctype, apply_mapping(content, mapping))
