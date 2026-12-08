"""Inspection templates (F226) and cleaning checklists with photo proof (F228).

A Rental Inspection Template lists the checks for one rental type (or all types when it has none) and one
task type, Cleaning or Inspection. A new Rental Housekeeping Task copies the matching template into its
`checks` table. Staff mark each check Pass or Fail and attach a photo where the template asks for proof.
A task cannot be marked Done while a check is still Pending or a required photo is missing. A Fail does not
block completion (the point of an inspection is to record it); `summary` reports it.
"""

import frappe
from frappe import _

from frappe_rental.services.setup import attachments

TEMPLATE = "Rental Inspection Template"
TASK = "Rental Housekeeping Task"
RESULTS = ("Pass", "Fail")


def template_for(rental_type: str | None, task_type: str) -> str | None:
	"""The enabled template for the type, else a general one (no type), else None."""
	for type_filter in (
		{"rental_type": rental_type} if rental_type else None,
		{"rental_type": ["is", "not set"]},
	):
		if type_filter is None:
			continue
		name = frappe.db.get_value(
			TEMPLATE, {"enabled": 1, "task_type": task_type, **type_filter}, "name", order_by="modified desc"
		)
		if name:
			return name
	return None


def _type_of_unit(unit: str | None) -> str | None:
	item = frappe.db.get_value("Rental Unit", unit, "rental_item") if unit else None
	return frappe.db.get_value("Rental Item", item, "rental_type") if item else None


def apply_template(task) -> None:
	"""Fill an empty checklist from the matching template (idempotent: a filled one is kept)."""
	if task.get("checks") or task.task_type not in ("Cleaning", "Inspection"):
		return
	name = template_for(_type_of_unit(task.rental_unit), task.task_type)
	if not name:
		return
	for row in frappe.get_doc(TEMPLATE, name).items:
		task.append("checks", {"item": row.item, "photo_required": row.photo_required, "result": "Pending"})


def validate_done(task) -> None:
	if task.status != "Done":
		return
	for row in task.get("checks") or []:
		if row.result not in RESULTS:
			frappe.throw(_("Check “{0}” is not answered yet").format(row.item))
		if row.photo_required and not row.photo:
			frappe.throw(_("Check “{0}” needs a photo").format(row.item))


def record(task_name: str, row_name: str, result: str, note: str | None = None, photo=None) -> dict:
	"""Set one check's result, note and (optionally) a photo given as a data URL."""
	if result not in (*RESULTS, "Pending"):
		frappe.throw(_("Result must be Pass or Fail"))
	task = frappe.get_doc(TASK, task_name)
	if task.status in ("Done", "Cancelled"):
		frappe.throw(_("This task is closed"))
	row = next((r for r in task.checks if r.name == row_name), None)
	if not row:
		frappe.throw(_("Check not found"), frappe.DoesNotExistError)
	row.result = result
	if note is not None:
		row.note = note
	if photo:
		row.photo = attachments.add(task, f"{task.name}-{row.idx}", photo)["file_url"]
	if task.status == "Open":
		task.status = "In Progress"
	task.save()
	return summary(task)


def summary(task) -> dict:
	rows = task.get("checks") or []
	return {
		"task": task.name,
		"status": task.status,
		"total": len(rows),
		"done": sum(1 for r in rows if r.result in RESULTS),
		"failed": [r.item for r in rows if r.result == "Fail"],
		"checks": [
			{
				"name": r.name,
				"item": r.item,
				"photo_required": r.photo_required,
				"result": r.result,
				"photo": r.photo,
				"note": r.note,
			}
			for r in rows
		],
	}
