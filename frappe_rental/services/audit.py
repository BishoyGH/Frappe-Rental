"""Audit trail (F169): who changed which field of a rental document, from Frappe's Version log.

Only Rental module DocTypes that track changes are listed. Reading is limited to Rental Admin and System
Manager. Version rows are read as the system because ``Version`` itself is System Manager only; the role check
here is the permission gate. Who merely viewed a document is not recorded by Frappe core and is out of scope.
"""

import csv
import io
import json

import frappe
from frappe import _
from frappe.utils import cint, getdate

ROLES = ("Rental Admin", "System Manager")
MAX_ROWS = 1000


def check_permission() -> None:
	if not set(ROLES) & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def tracked_doctypes() -> list[str]:
	return frappe.get_all("DocType", filters={"module": "Rental", "track_changes": 1}, pluck="name")


def changes(doctype=None, name=None, user=None, from_date=None, to_date=None, limit=200) -> list[dict]:
	check_permission()
	allowed = tracked_doctypes()
	if doctype and doctype not in allowed:
		frappe.throw(_("{0} has no audit trail").format(doctype))
	filters = {"ref_doctype": doctype or ["in", allowed]}
	if name:
		filters["docname"] = name
	if user:
		filters["owner"] = user
	if from_date or to_date:
		start = getdate(from_date) if from_date else "1900-01-01"
		end = f"{getdate(to_date)} 23:59:59" if to_date else "2999-12-31 23:59:59"
		filters["creation"] = ["between", [start, end]]
	rows = frappe.get_all(
		"Version",
		filters=filters,
		fields=["name", "ref_doctype", "docname", "owner", "creation", "data"],
		order_by="creation desc",
		limit=max(1, min(cint(limit), MAX_ROWS)),
	)
	out = []
	for row in rows:
		try:
			data = json.loads(row.data or "{}")
		except ValueError:
			data = {}
		for field, old, new in data.get("changed") or []:
			out.append(
				{
					"at": row.creation,
					"user": row.owner,
					"doctype": row.ref_doctype,
					"name": row.docname,
					"field": field,
					"old": old,
					"new": new,
				}
			)
	return out


def export_csv(**kwargs) -> str:
	buffer = io.StringIO()
	writer = csv.writer(buffer)
	columns = ("at", "user", "doctype", "name", "field", "old", "new")
	writer.writerow(columns)
	for row in changes(**kwargs):
		writer.writerow([_safe(row[c]) for c in columns])
	return buffer.getvalue()


def _safe(value) -> str:
	"""Neutralise spreadsheet formulas in exported text."""
	text = "" if value is None else str(value)
	return "'" + text if text[:1] in ("=", "+", "-", "@") else text
