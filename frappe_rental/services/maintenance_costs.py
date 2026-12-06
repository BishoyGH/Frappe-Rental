"""Maintenance work cost tracking (F220): the cost recorded on maintenance tasks, by unit and by month.

Only Done tasks of type Maintenance count, dated by completion. Cost per unit also shows the task count and
the average per task, so a unit that keeps breaking stands out. Work orders are the existing housekeeping tasks
(open, assign, close with a cost); this adds the roll-up.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate

TASK = "Rental Housekeeping Task"


def _done(from_date, to_date, unit=None):
	if not frappe.has_permission(TASK, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	filters = {
		"task_type": "Maintenance",
		"status": "Done",
		"completed_on": ["between", [f"{getdate(from_date)} 00:00:00", f"{getdate(to_date)} 23:59:59"]],
	}
	if unit:
		filters["rental_unit"] = unit
	return frappe.get_all(TASK, filters, ["rental_unit", "cost", "parts_cost", "completed_on"])


def by_unit(from_date, to_date) -> list[dict]:
	totals: dict[str, dict] = {}
	for row in _done(from_date, to_date):
		item = totals.setdefault(row.rental_unit, {"unit": row.rental_unit, "tasks": 0, "cost": 0.0})
		item["tasks"] += 1
		item["cost"] += flt(row.cost) + flt(row.parts_cost)
	out = []
	for item in totals.values():
		item["cost"] = flt(item["cost"], 2)
		item["average"] = flt(item["cost"] / item["tasks"], 2)
		out.append(item)
	return sorted(out, key=lambda i: (-i["cost"], i["unit"]))


def by_month(from_date, to_date, unit=None) -> list[dict]:
	months: dict[str, float] = {}
	for row in _done(from_date, to_date, unit):
		key = getdate(row.completed_on).strftime("%Y-%m")
		months[key] = months.get(key, 0.0) + flt(row.cost) + flt(row.parts_cost)
	return [{"month": k, "cost": flt(v, 2)} for k, v in sorted(months.items())]
