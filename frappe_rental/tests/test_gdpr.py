"""GDPR export and erase (F172)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.api import customer as api
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27


class TestGdpr(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	book = t27.TestHandover.book

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")

	def new_customer(self):
		doc = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": f"F172 {random_string(6)}",
				"customer_type": "Individual",
			}
		).insert()
		contact = frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Pat",
				"email_ids": [{"email_id": f"{random_string(6)}@example.com", "is_primary": 1}],
				"links": [{"link_doctype": "Customer", "link_name": doc.name}],
			}
		).insert()
		frappe.db.set_value("Customer", doc.name, "rental_preferences", "Ground floor")
		return doc.name, contact.name

	def test_export_lists_personal_data(self):
		name, contact = self.new_customer()
		out = api.export_data(name)
		self.assertEqual(out["customer"]["preferences"], "Ground floor")
		self.assertEqual(len(out["contacts"]), 1)
		self.assertIn("bookings", out)

	def test_erase_anonymises_and_is_repeatable(self):
		name, contact = self.new_customer()
		out = api.erase_data(name)
		self.assertEqual(out["contacts"], 1)
		self.assertFalse(frappe.db.exists("Contact", contact))
		row = frappe.db.get_value(
			"Customer", name, ["customer_name", "rental_preferences", "disabled"], as_dict=True
		)
		self.assertTrue(row.customer_name.startswith("Erased customer"))
		self.assertEqual((row.rental_preferences, row.disabled), (None, 1))
		self.assertEqual(api.erase_data(name)["contacts"], 0)

	def test_erase_refused_with_open_booking(self):
		booking, _unit = self.book("None", start="2031-12-01 10:00", end="2031-12-03 10:00")
		with self.assertRaises(frappe.ValidationError):
			api.erase_data(booking.customer)
		self.assertFalse(
			frappe.db.get_value("Customer", booking.customer, "customer_name").startswith("Erased")
		)

	def test_only_managers(self):
		name, _contact = self.new_customer()
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.export_data(name)
		with self.assertRaises(frappe.PermissionError):
			api.erase_data(name)
