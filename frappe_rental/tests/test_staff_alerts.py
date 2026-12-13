"""Staff alerts (T38): default in-app alerts by role, configurable rules, optional email."""

from datetime import timedelta
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime, random_string

from frappe_rental.services.operations import events, visits
from frappe_rental.tests.test_contracts import active


def staff_user(role: str) -> str:
	email = f"t38-{random_string(6)}@example.com".lower()
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": "T38",
			"send_welcome_email": 0,
			"roles": [{"role": role}],
		}
	).insert(ignore_permissions=True)  # test fixture
	return email


def unread(user: str, name: str) -> list[str]:
	return frappe.get_all(
		"Notification Log", filters={"for_user": user, "document_name": name}, pluck="subject"
	)


class TestStaffAlerts(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Alert Rule")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Alert Rule")

	def test_defaults_alert_managers_in_app_only(self):
		manager, agent = staff_user("Rental Manager"), staff_user("Rental Agent")
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		with patch.object(frappe, "sendmail") as mail:
			events.emit("sla_breached", doc, key="v1")
			events.emit("sla_breached", doc, key="v1")  # fires once
		self.assertEqual(len(unread(manager, doc.name)), 1)
		self.assertIn(doc.name, unread(manager, doc.name)[0])
		self.assertEqual(unread(agent, doc.name), [])  # not a default recipient of SLA alerts
		mail.assert_not_called()

	def test_scheduler_breach_alerts_once(self):
		manager = staff_user("Rental Manager")
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		visits.request_service(doc, "Broken")
		later = now_datetime() + timedelta(hours=5)
		self.assertEqual(visits.check_sla(later), 1)
		self.assertEqual(visits.check_sla(later), 0)
		self.assertEqual(len(unread(manager, doc.name)), 1)
