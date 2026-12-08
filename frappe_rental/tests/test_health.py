"""Health check and setup health (F186, F218) and database maintenance (F189)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import health as api
from frappe_rental.services.operations import health
from frappe_rental.services.setup import db_maintenance


class TestHealth(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def test_status_is_ok_and_reveals_no_config(self):
		out = api.check()
		self.assertEqual(out, {"status": "ok", "database": "ok", "cache": "ok"})

	def test_setup_issues_name_missing_settings(self):
		old = frappe.db.get_single_value("Rental Settings", "default_price_list")
		frappe.db.set_single_value("Rental Settings", "default_price_list", None)
		targets = {i["target"] for i in api.setup_issues()}
		self.assertIn("default_price_list", targets)
		frappe.db.set_single_value("Rental Settings", "default_price_list", old)

	def test_setup_issues_need_permission(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.setup_issues()

	def test_db_maintenance_analyzes_rental_tables(self):
		done = db_maintenance.run()
		self.assertIn("Rental Booking", done)
		self.assertTrue(health.status()["status"])
