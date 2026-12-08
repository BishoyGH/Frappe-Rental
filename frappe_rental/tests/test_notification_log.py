"""Notification delivery log and resend (F122)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.operations import notification_log


def queue(status, reference):
	doc = frappe.get_doc(
		{
			"doctype": "Email Queue",
			"sender": "test@example.com",
			"message": "x",
			"status": status,
			"reference_doctype": "Rental Event Log",
			"reference_name": reference,
			"error": "boom" if status == "Error" else None,
			"recipients": [
				{"recipient": "guest@example.com", "status": "Sent" if status == "Sent" else "Not Sent"}
			],
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


class TestNotificationLog(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def test_list_and_resend_only_failed(self):
		bad = queue("Error", "NL-REF-1")
		sent = queue("Sent", "NL-REF-2")
		rows = {r["name"]: r for r in notification_log.list_messages()}
		self.assertTrue(rows[bad]["can_resend"])
		self.assertFalse(rows[sent]["can_resend"])
		self.assertEqual(rows[bad]["recipients"], ["guest@example.com"])
		self.assertEqual([r["name"] for r in notification_log.list_messages(reference="NL-REF-2")], [sent])
		self.assertEqual(
			[r["name"] for r in notification_log.list_messages(status="Error", reference="NL-REF-1")], [bad]
		)

		self.assertEqual(notification_log.resend(bad)["status"], "Not Sent")
		self.assertEqual(frappe.db.get_value("Email Queue", bad, "status"), "Not Sent")
		self.assertFalse(frappe.db.get_value("Email Queue", bad, "error"))
		self.assertEqual(frappe.db.get_value("Email Queue Recipient", {"parent": bad}, "status"), "Not Sent")
		with self.assertRaises(frappe.ValidationError):
			notification_log.resend(sent)  # already delivered
		with self.assertRaises(frappe.DoesNotExistError):
			notification_log.resend("nope")
