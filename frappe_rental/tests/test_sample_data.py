"""Sample data reset and clear (F213)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import setup as api
from frappe_rental.services.setup import sample_data, wizard
from frappe_rental.tests import test_erpnext_sync as t16


class TestSampleData(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		frappe.set_user("Administrator")
		sample_data.clear()

	def test_wizard_sample_is_cleared_and_reset_recreates_it(self):
		out = api.wizard_apply("property")

		self.assertTrue(out["items"])
		before = api.sample_data_preview()
		self.assertGreaterEqual(before["items"], 1)
		cleared = api.clear_sample_data()
		self.assertTrue(cleared["items"])
		self.assertEqual(api.sample_data_preview()["items"] - len(cleared["kept"]) >= 0, True)
		again = api.clear_sample_data()  # idempotent
		self.assertEqual(again["items"], [])
		made = api.reset_sample_data("property")
		self.assertTrue(made["created"]["items"])

	def test_item_with_a_booking_is_kept(self):
		api.wizard_apply("property")
		item = frappe.db.get_value(
			"Rental Item",
			{
				"item_name": next(
					iter(
						sample_data.sample_item_names()
						& {i for t in wizard.BUSINESS_TYPES["property"]["types"].values() for i in t[:1]}
					)
				)
			},
		)
		self.assertTrue(item)
		original = sample_data._in_use
		sample_data._in_use = lambda i: i == item
		try:
			out = api.clear_sample_data()
		finally:
			sample_data._in_use = original
		self.assertIn(item, out["kept"])
		self.assertTrue(frappe.db.exists("Rental Item", item))

	def test_needs_permission(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.clear_sample_data()
