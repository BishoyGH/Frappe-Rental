"""Customer invoice batching and message language edited from the staff app (F049)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import customer as api
from frappe_rental.tests.utils import make_customer


class TestCustomerSettings(FrappeTestCase):
	def setUp(self):
		self.customer = make_customer()

	def test_defaults_are_empty(self):
		out = api.get_settings(self.customer)
		self.assertEqual((out["invoice_batch"], out["notify_language"]), ("", ""))
		self.assertEqual(out["batch_choices"], ["Weekly", "Monthly"])

	def test_save_and_clear(self):
		out = api.save_settings(self.customer, invoice_batch="Monthly", notify_language="ar")
		self.assertEqual((out["invoice_batch"], out["notify_language"]), ("Monthly", "ar"))
		self.assertEqual(frappe.db.get_value("Customer", self.customer, "rental_invoice_batch"), "Monthly")
		out = api.save_settings(self.customer, invoice_batch="", notify_language="")
		self.assertEqual((out["invoice_batch"], out["notify_language"]), ("", ""))

	def test_rejects_bad_values(self):
		with self.assertRaises(frappe.ValidationError):
			api.save_settings(self.customer, invoice_batch="Daily")
		with self.assertRaises(frappe.ValidationError):
			api.save_settings(self.customer, notify_language="zz-nope")

	def test_needs_write_permission(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.save_settings(self.customer, invoice_batch="Weekly")
		finally:
			frappe.set_user("Administrator")
