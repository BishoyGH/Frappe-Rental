"""Delivery log for notification emails, with resend (F122).

Frappe's Notifications queue their emails against the Rental Event Log row that triggered them, so the Email
Queue already knows what was sent, to whom and how it ended. This module reads that history for staff and
puts failed emails back in the queue.
"""

import frappe
from frappe import _
from frappe.utils import cint

RESENDABLE = ("Error", "Expired")
LOG = "Rental Event Log"


def list_messages(status: str | None = None, reference: str | None = None, limit: int = 50) -> list[dict]:
	"""Newest first: one row per queued email, with the event that caused it."""
	filters = {"reference_doctype": LOG}
	if status:
		filters["status"] = status
	if reference:
		filters["reference_name"] = reference
	rows = frappe.get_all(
		"Email Queue",
		filters=filters,
		fields=["name", "status", "reference_name", "error", "creation", "modified"],
		order_by="creation desc, name desc",
		limit_page_length=min(max(cint(limit), 1), 200),
	)
	for row in rows:
		row["recipients"] = frappe.get_all(
			"Email Queue Recipient", filters={"parent": row["name"]}, pluck="recipient", order_by="idx"
		)
		row["event"] = frappe.db.get_value(LOG, row["reference_name"], "event")
		row["can_resend"] = row["status"] in RESENDABLE
	return rows


def resend(name: str) -> dict:
	"""Queue a failed or expired email again. Others are left alone (a sent email is not sent twice)."""
	row = frappe.db.get_value(
		"Email Queue", {"name": name, "reference_doctype": LOG}, ["name", "status"], as_dict=True
	)
	if not row:
		frappe.throw(_("Message not found"), frappe.DoesNotExistError)
	if row.status not in RESENDABLE:
		frappe.throw(_("Only failed or expired messages can be sent again"))
	frappe.db.set_value("Email Queue", name, {"status": "Not Sent", "error": None}, update_modified=False)
	frappe.db.sql(
		"update `tabEmail Queue Recipient` set status = 'Not Sent' where parent = %s and status != 'Sent'",
		name,
	)
	return {"name": name, "status": "Not Sent"}
