"""Staff alerts (T38): default in-app alerts by role, configurable rules, optional email."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.operations import events
from frappe_rental.tests.alert_helpers import active, staff_user, unread


class TestStaffAlerts(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Alert Rule")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Alert Rule")

	def test_defaults_alert_managers_in_app_only(self):
		manager, agent = staff_user("Rental Manager"), staff_user("Rental Agent")
		doc = active()
		with patch.object(frappe, "sendmail") as mail:
			events.emit("order_signed", doc, key="v1")
			events.emit("order_signed", doc, key="v1")  # fires once
		self.assertEqual(len(unread(manager, doc.name)), 1)
		self.assertIn(doc.name, unread(manager, doc.name)[0])
		self.assertEqual(unread(agent, doc.name), [])  # not a default recipient of this alert
		mail.assert_not_called()
