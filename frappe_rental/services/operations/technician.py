"""Technician mobile view (F158): the jobs one person has to do, on one phone-sized list.

Housekeeping tasks that are open and either assigned to the user or still unassigned, with checklist progress,
and maintenance visits (Planned or Booked) that are due within the look-ahead window, oldest first. Completing
goes through the existing paths (`housekeeping.complete`, `visits.complete`), so checklists, photo proof and
SLA stamps behave exactly as on the desk.
"""

import frappe
from frappe.utils import add_days, getdate, nowdate

from frappe_rental.services.core import inspections
from frappe_rental.services.operations import housekeeping, visits

LOOKAHEAD_DAYS = 7
MAX_ROWS = 50


def my_tasks(user: str) -> list[dict]:
	rows = frappe.get_list(
		housekeeping.DOCTYPE,
		filters={"status": ["not in", housekeeping.CLOSED]},
		or_filters=[["assigned_to", "=", user], ["assigned_to", "is", "not set"]],
		fields=["name", "rental_unit", "task_type", "status", "due_by", "assigned_to"],
		order_by="due_by asc",
		limit=MAX_ROWS,
	)
	for row in rows:
		summary = inspections.summary(frappe.get_doc(housekeeping.DOCTYPE, row.name))
		row["checks_total"], row["checks_done"] = summary["total"], summary["done"]
		row["mine"] = row.assigned_to == user
	return rows


def due_visits(today=None) -> list[dict]:
	horizon = add_days(getdate(today or nowdate()), LOOKAHEAD_DAYS)
	rows = frappe.get_list(
		"Rental Contract Visit",
		parent_doctype="Rental Contract",
		filters={"status": ["in", list(visits.OPEN)], "planned_date": ["<=", horizon]},
		fields=[
			"name",
			"parent",
			"planned_date",
			"visit_type",
			"status",
			"site",
			"sla_breached",
			"technician",
		],
		order_by="planned_date asc",
		limit=MAX_ROWS,
	)
	for row in rows:
		row["contract"] = row.pop("parent")
		row["planned_date"] = str(row["planned_date"])
		row["overdue"] = getdate(row["planned_date"]) < getdate(today or nowdate())
	return rows


def my_jobs(user: str, today=None) -> dict:
	return {"tasks": my_tasks(user), "visits": due_visits(today)}
