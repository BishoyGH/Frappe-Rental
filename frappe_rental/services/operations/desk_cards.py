"""Native Number Cards and Dashboard Charts for the report packs (A020).

The registry in ``report_packs`` stays the source of truth. ``sync`` creates one Custom Number Card per KPI and one
Dashboard Chart per chartable report, idempotently; both call back into the registry, so permissions and pack
scoping are the same as in the staff app.
"""

import frappe

from frappe_rental.services.operations import report_packs

CARD_METHOD = "frappe_rental.services.operations.desk_cards.card_value"
PREFIX = "Rental: "


def card_value(filters=None):
	"""Value of one KPI (called by a Custom Number Card)."""
	key = (frappe.parse_json(filters) if isinstance(filters, str) else filters or {}).get("key")
	kpi = report_packs.KPIS.get(key)
	if not kpi or not frappe.has_permission(kpi["doctype"], "read"):
		return {"value": 0, "fieldtype": "Int"}
	value = kpi["fn"](report_packs._scope(kpi["pack"]))
	fieldtype = {"money": "Currency", "percent": "Percent"}.get(kpi["kind"], "Float")
	return {"value": value or 0, "fieldtype": fieldtype}


def sync() -> list[str]:
	"""Create the missing Number Cards. Existing ones are left alone so a manager's edits survive."""
	made = []
	for k in report_packs.KPIS.values():
		name = PREFIX + k["label"]
		if frappe.db.exists("Number Card", name):
			continue
		frappe.get_doc(
			{
				"doctype": "Number Card",
				"name": name,
				"label": name,
				"type": "Custom",
				"document_type": k["doctype"],
				"method": CARD_METHOD,
				"filters_json": frappe.as_json({"key": k["key"]}),
				"module": "Rental",
				"is_public": 1,
				"is_standard": 0,
			}
		).insert(ignore_permissions=True)  # bundled cards installed on migrate
		made.append(name)
	chart = PREFIX + "Revenue by type"
	if not frappe.db.exists("Dashboard Chart", chart):
		frappe.get_doc(
			{
				"doctype": "Dashboard Chart",
				"name": chart,
				"chart_name": chart,
				"chart_type": "Report",
				"report_name": "Rental Revenue",
				"use_report_chart": 1,
				"type": "Bar",
				"module": "Rental",
				"is_public": 1,
				"is_standard": 0,
				"filters_json": "{}",
			}
		).insert(ignore_permissions=True)  # bundled chart installed on migrate
		made.append(chart)
	return made
