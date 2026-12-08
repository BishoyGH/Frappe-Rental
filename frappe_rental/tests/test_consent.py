"""Consent records (F179) and two-factor enforcement (F170)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.api import customer as customer_api
from frappe_rental.api import health as health_api
from frappe_rental.services.setup import two_factor


class TestConsent(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def customer(self):
		return frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": f"F179 {random_string(6)}",
				"customer_type": "Individual",
			}
		).insert()

	def test_record_is_idempotent_and_keeps_first_timestamp(self):
		c = self.customer()
		first = customer_api.record_consent(c.name, 1, "2026-12")
		self.assertEqual(first["marketing_consent"], 1)
		self.assertEqual(first["terms_version"], "2026-12")
		again = customer_api.record_consent(c.name, 1, "2026-12")
		self.assertEqual(again["recorded_on"], first["recorded_on"])
		withdrawn = customer_api.record_consent(c.name, 0)
		self.assertEqual(withdrawn["marketing_consent"], 0)
		self.assertEqual(withdrawn["terms_version"], "2026-12")

	def test_unknown_customer_and_long_version(self):
		with self.assertRaises(frappe.ValidationError):
			customer_api.record_consent("nobody-f179", 1)
		with self.assertRaises(frappe.ValidationError):
			customer_api.record_consent(self.customer().name, 1, "x" * 41)

	def test_two_factor_enforce_and_permission(self):
		before = two_factor.status()
		try:
			after = health_api.two_factor_enforce(1)
			self.assertEqual(after["enabled"], 1)
			self.assertTrue(all(v == 1 for v in after["roles"].values()))
			self.assertTrue(after["roles"])
			frappe.set_user("Guest")
			with self.assertRaises(frappe.PermissionError):
				health_api.two_factor_status()
		finally:
			frappe.set_user("Administrator")
			for role, value in before["roles"].items():
				frappe.db.set_value("Role", role, "two_factor_auth", value)
			frappe.db.set_single_value("System Settings", "enable_two_factor_auth", before["enabled"])
