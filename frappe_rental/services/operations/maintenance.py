"""Preventive maintenance plans (F219): a recurring job for a unit every N days.

A plan has an interval in days and the date it was last done. ``next_due`` is that date plus the interval
(counted from the day the plan was first saved when the job was never done). The daily ``run`` opens one
Maintenance task per plan once ``next_due`` minus ``lead_days`` is reached; it never opens a second while one
is open. Closing the task as Done records ``last_done`` and moves ``next_due`` on. A cancelled task leaves the
plan due, so the next run opens a fresh one. Usage based intervals (hours, kilometres) are not part of this.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, get_datetime, getdate, nowdate

TASK = "Rental Housekeeping Task"
CLOSED = ("Done", "Cancelled")


def validate(doc) -> None:
	if cint(doc.interval_days) < 1:
		frappe.throw(_("The interval must be at least one day"))
	if cint(doc.lead_days) < 0 or cint(doc.lead_days) >= cint(doc.interval_days):
		frappe.throw(_("Lead days must be between 0 and the interval"))
	doc.next_due = add_days(
		getdate(doc.last_done) if doc.last_done else getdate(nowdate()), cint(doc.interval_days)
	)


def open_task(plan: str) -> str | None:
	return frappe.db.get_value(TASK, {"maintenance_plan": plan, "status": ["not in", CLOSED]})


def run(today=None) -> list[str]:
	"""Daily job: open a task for each plan that is due and has none open. Returns the new task names."""
	today = getdate(today or nowdate())
	made = []
	plans = frappe.get_all(
		"Rental Maintenance Plan",
		filters={"enabled": 1, "next_due": ["is", "set"]},
		fields=["name", "rental_unit", "title", "next_due", "lead_days", "assigned_to"],
		order_by="next_due",
	)
	for plan in plans:
		if getdate(plan.next_due) > add_days(today, cint(plan.lead_days)) or open_task(plan.name):
			continue
		task = frappe.get_doc(
			{
				"doctype": TASK,
				"rental_unit": plan.rental_unit,
				"task_type": "Maintenance",
				"status": "Open",
				"due_by": get_datetime(f"{getdate(plan.next_due)} 23:59:59"),
				"assigned_to": plan.assigned_to,
				"maintenance_plan": plan.name,
				"notes": plan.title,
			}
		)
		task.flags.ignore_permissions = True  # opened by the scheduler from a plan staff configured
		task.insert()
		made.append(task.name)
	return made


def on_task_closed(task) -> None:
	"""A plan's task was closed: when it was done, record it and schedule the next one."""
	if task.status != "Done":
		return
	plan = frappe.get_doc("Rental Maintenance Plan", task.maintenance_plan)
	plan.last_done = getdate(task.completed_on or nowdate())
	plan.flags.ignore_permissions = True  # the task's completion updates its own plan
	plan.save()
