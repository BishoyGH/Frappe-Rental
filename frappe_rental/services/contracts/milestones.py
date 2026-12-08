"""Contract milestones and reminders (F235).

Staff list dated milestones on a contract (insurance certificate due, first review, handover of keys). The
daily ``run`` emits one ``contract_milestone`` event per open milestone once ``reminder_days`` before its
due date is reached, so alerts, Notifications and webhooks pick it up like any other event.
"""

import frappe
from frappe.utils import add_days, getdate, nowdate

RUNNING = ("Active", "Ending")


def run(today=None) -> list[str]:
	"""Emit reminders for open milestones that entered their window. Safe to run twice."""
	from frappe_rental.services.operations import events

	today = getdate(today or nowdate())
	reminded = []
	for contract in frappe.get_all("Rental Contract", filters={"status": ["in", RUNNING]}, pluck="name"):
		doc = frappe.get_doc("Rental Contract", contract)
		for row in doc.get("milestones") or []:
			if row.done or row.reminded_on:
				continue
			if today < add_days(getdate(row.due_date), -(row.reminder_days or 0)):
				continue
			if events.emit(
				"contract_milestone",
				doc,
				key=row.name,
				extra={
					"milestone": row.title,
					"due_date": row.due_date,
					"overdue": today > getdate(row.due_date),
				},
			):
				reminded.append(row.name)
			frappe.db.set_value(
				"Rental Contract Milestone", row.name, "reminded_on", today, update_modified=False
			)
	return reminded
