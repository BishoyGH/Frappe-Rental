"""Script Report over the report-pack registry (A020). The registry stays the source; this is the Desk window on it."""

import frappe
from frappe import _

from frappe_rental.services.operations import report_packs

_TYPES = {"Int": "Int", "Float": "Float", "Currency": "Currency", "Date": "Date", "Percent": "Percent"}


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not f.report_key:
		frappe.throw(_("Choose a report"))
	res = report_packs.run(f.report_key, f.from_date, f.to_date)
	columns = [
		{
			"fieldname": c["key"],
			"label": c["label"],
			"fieldtype": _TYPES.get(c.get("type"), "Data"),
			"width": 140,
		}
		for c in res["columns"]
	]
	return columns, res["rows"]


@frappe.whitelist()
def report_options() -> list[dict]:
	"""Reports of the enabled packs the user may read, for the filter's dropdown."""
	return [
		{"value": r["key"], "label": f"{p['label']}: {r['label']}"}
		for p in report_packs.catalogue()
		for r in p["reports"]
	]
