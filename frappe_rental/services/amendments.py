"""Booking amendment history (F006): who changed what on one booking, from Frappe's Version log.

Unlike the Rental Admin only audit trail (F169), this is read with plain read permission on the booking, so
the staff member who can open a booking can see its history. Each entry carries the changed fields and the
added, removed or edited lines and charges as a diff. Version rows are read as the system because ``Version``
is System Manager only; the booking permission check is the gate.
"""

import json

import frappe
from frappe import _

BOOKING = "Rental Booking"


def history(booking: str, limit: int = 100) -> list[dict]:
	if not frappe.has_permission(BOOKING, "read", doc=booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	rows = frappe.get_all(
		"Version",
		filters={"ref_doctype": BOOKING, "docname": booking},
		fields=["name", "owner", "creation", "data"],
		order_by="creation desc",
		limit=max(1, min(int(limit), 500)),
	)
	out = []
	for row in rows:
		entry = diff(row.data)
		if entry["fields"] or entry["rows"]:
			out.append({"at": row.creation, "user": row.owner, **entry})
	return out


def diff(data) -> dict:
	try:
		data = json.loads(data or "{}")
	except ValueError:
		data = {}
	fields = [{"field": f, "old": o, "new": n} for f, o, n in data.get("changed") or []]
	rows = []
	for kind, key in (("added", "added"), ("removed", "removed")):
		for table, values in data.get(key) or []:
			rows.append({"change": kind, "table": table, "values": _brief(values)})
	for table, _idx, _name, changes in data.get("row_changed") or []:
		rows.append(
			{
				"change": "edited",
				"table": table,
				"fields": [{"field": f, "old": o, "new": n} for f, o, n in changes],
			}
		)
	return {"fields": fields, "rows": rows}


def _brief(values) -> dict:
	skip = ("name", "owner", "creation", "modified", "modified_by", "docstatus", "idx", "parent", "doctype")
	return {k: v for k, v in (values or {}).items() if k not in skip and v not in (None, "")}
