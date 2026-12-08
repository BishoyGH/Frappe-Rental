"""low-bandwidth catalogue (F168), pricing rule permissions (F029, F030)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import pricing_rules as api
from frappe_rental.tests.test_staff_alerts import staff_user
from frappe_rental.www.rentals import index


class TestLiteCatalogueAndPricingRoles(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.form_dict.pop("lite", None)

	def test_lite_catalogue_flag_and_toggle_link(self):
		self.assertFalse(index.lite_mode({}))
		self.assertTrue(index.lite_mode({"lite": "1"}))
		self.assertFalse(index.lite_mode({"lite": "0"}))
		frappe.form_dict.update({"lite": "1", "rental_type": "Boat"})
		context = index.get_context(frappe._dict())
		self.assertTrue(context.lite)
		self.assertIn("lite=0", context.lite_url)  # the link goes back to the full version
		self.assertIn("rental_type=Boat", context.lite_url)  # and keeps the filters
		frappe.form_dict["lite"] = "0"
		self.assertIn("lite=1", index.get_context(frappe._dict()).lite_url)

	def test_pricing_rules_need_the_right_role(self):
		agent = staff_user("Rental Agent")
		frappe.set_user(agent)
		self.assertIn("rows", api.tax_rule_list())
		self.assertFalse(api.package_list()["can_edit"])
		for call in (
			lambda: api.save_tax_rule("Sneaky", "Exempt"),
			lambda: api.save_package("Sneaky", "Device", 5),
			lambda: api.toggle_tax_rule("x", 0),
			lambda: api.toggle_package("x", 0),
		):
			with self.assertRaises(frappe.PermissionError):
				call()
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.tax_rule_list()
