"""White-label branding settings (F088)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import branding as api
from frappe_rental.tests.test_staff_alerts import staff_user
from frappe_rental.www import rental as www


class TestBranding(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		api.save_brand()

	def tearDown(self):
		frappe.set_user("Administrator")
		api.save_brand()

	def test_defaults_and_save(self):
		self.assertEqual(api.get_brand(), {"name": "Rental", "logo": None, "color": None})
		out = api.save_brand("  Harbor Rentals ", "/files/logo.png", "#0f766e")
		self.assertEqual(out, {"name": "Harbor Rentals", "logo": "/files/logo.png", "color": "#0f766e"})
		self.assertEqual(www.boot_data()["brand"]["name"], "Harbor Rentals")
		self.assertEqual(www.portal_boot()["brand"]["color"], "#0f766e")

	def test_bad_values_are_refused(self):
		for bad in (
			{"color": "red"},
			{"color": "#12345"},
			{"color": "url(javascript:alert(1))"},
			{"logo": "javascript:alert(1)"},
			{"logo": "http://example.com/a.png"},
			{"name": "x" * 61},
		):
			with self.assertRaises(frappe.ValidationError):
				api.save_brand(**bad)
		self.assertEqual(api.get_brand()["color"], None)

	def test_only_settings_writers_save(self):
		frappe.set_user(staff_user("Rental Agent"))
		with self.assertRaises(frappe.PermissionError):
			api.save_brand("Mine")
