import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import preferences as api
from frappe_rental.tests.test_staff_app import make_user


class TestUserPrefs(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_save_validate_and_isolate(self):
		a, b = make_user("Rental Agent"), make_user("Rental Agent")
		frappe.set_user(a)
		out = api.save_preferences({"theme": "dark", "timezone": "Africa/Cairo"})
		self.assertEqual((out["theme"], out["timezone"]), ("dark", "Africa/Cairo"))
		with self.assertRaises(frappe.ValidationError):
			api.save_preferences({"theme": "pink"})
		with self.assertRaises(frappe.ValidationError):
			api.save_preferences({"bogus": 1})
		with self.assertRaises(frappe.ValidationError):
			api.save_preferences({"favourites": [{"doctype": "User", "name": "x"}]})
		frappe.set_user(b)
		self.assertNotIn("theme", api.get_preferences())

	def test_favourites_toggle(self):
		frappe.set_user("Administrator")
		out = api.save_preferences(
			{
				"favourites": [
					{"doctype": "Rental Unit", "name": "U1"},
					{"doctype": "Rental Unit", "name": "U1"},
				]
			}
		)
		self.assertEqual(len(out["favourites"]), 1)
		self.assertTrue(frappe.has_permission("Rental Settings", "read"))
		self.assertEqual(len(api.toggle_favourite("Rental Settings", "Rental Settings")["favourites"]), 2)
		self.assertEqual(len(api.toggle_favourite("Rental Settings", "Rental Settings")["favourites"]), 1)
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.get_preferences()
