"""Internal notes on bookings with @mentions (F011).

A note is a normal Comment, so it shows in the booking activity. ``@user@example.com`` mentions of enabled users
create a Notification Log entry for that user. Mentions of users who cannot read the booking are ignored.
"""

import re

import frappe
from frappe import _

MENTION = re.compile(r"@([\w.+-]+@[\w-]+(?:\.[\w-]+)+)")
MAX_LENGTH = 2000


def mentioned_users(text: str, booking) -> list[str]:
	users = []
	for email in dict.fromkeys(MENTION.findall(text or "")):
		if frappe.db.get_value("User", email, "enabled") and frappe.has_permission(
			"Rental Booking", "read", booking, user=email
		):
			users.append(email)
	return users


def add_note(booking, text: str) -> dict:
	text = (text or "").strip()
	if not text:
		frappe.throw(_("Write a note first"))
	if len(text) > MAX_LENGTH:
		frappe.throw(_("A note can have at most {0} characters").format(MAX_LENGTH))
	booking.add_comment("Comment", frappe.utils.escape_html(text))
	users = [u for u in mentioned_users(text, booking) if u != frappe.session.user]
	for user in users:
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": user,
				"from_user": frappe.session.user,
				"type": "Mention",
				"document_type": booking.doctype,
				"document_name": booking.name,
				"subject": _("{0} mentioned you in a note on {1}").format(frappe.session.user, booking.name),
			}
		).insert(
			ignore_permissions=True
		)  # a system notice for a user the author named; no document access given
	return {"mentioned": users}
