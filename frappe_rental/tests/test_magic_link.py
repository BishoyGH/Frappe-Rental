"""Magic-link login switch (F084)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import health as health_api
from frappe_rental.services.setup import magic_link


class TestMagicLink(FrappeTestCase):
	def test_enable_disable_and_permission(self):
		before = magic_link.status()
		try:
			after = health_api.magic_link_enable(1, 15)
			self.assertEqual(after, {"enabled": 1, "expiry_minutes": 15})
			self.assertEqual(health_api.magic_link_status(), after)
			self.assertEqual(health_api.magic_link_enable(0, 15)["enabled"], 0)
			for bad in (0, 61):
				with self.assertRaises(frappe.ValidationError):
					health_api.magic_link_enable(1, bad)
			frappe.set_user("Guest")
			with self.assertRaises(frappe.PermissionError):
				health_api.magic_link_status()
		finally:
			frappe.set_user("Administrator")
			frappe.db.set_single_value(
				"System Settings",
				{
					"login_with_email_link": before["enabled"],
					"login_with_email_link_expiry": before["expiry_minutes"],
				},
			)
