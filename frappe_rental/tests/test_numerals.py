"""Numerals setting (F262): Western or Arabic-Indic digits, default by language, per-user override, PDFs."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import user_prefs
from frappe_rental.services.setup import numerals, print_layouts


class TestNumerals(FrappeTestCase):
	def setUp(self):
		self._lang = frappe.local.lang
		self.addCleanup(setattr, frappe.local, "lang", self._lang)
		frappe.db.set_single_value("Rental Settings", "numerals", "")

	def test_convert_both_ways(self):
		self.assertEqual(
			numerals.convert("EGP 1,250.50 on 2026-12-07", "Arabic-Indic"), "EGP ١,٢٥٠.٥٠ on ٢٠٢٦-١٢-٠٧"
		)
		self.assertEqual(numerals.convert("٢٠٢٦ و ۱۲", "Western"), "2026 و 12")
		self.assertEqual(numerals.convert(None, "Western"), "")
		self.assertEqual(numerals.convert(15, "Arabic-Indic"), "١٥")

	def test_default_follows_language(self):
		frappe.local.lang = "ar"
		self.assertEqual(numerals.get_mode("Administrator"), "Arabic-Indic")
		self.assertEqual(numerals.get_mode("Guest", "ar-EG"), "Arabic-Indic")
		frappe.local.lang = "en"
		self.assertEqual(numerals.get_mode("Administrator"), "Western")

	def test_setting_then_user_override(self):
		frappe.local.lang = "ar"
		frappe.db.set_single_value("Rental Settings", "numerals", "Western")
		self.assertEqual(numerals.get_mode("Administrator"), "Western")
		user_prefs.save({"numerals": "Arabic-Indic"})
		self.addCleanup(user_prefs.save, {"numerals": "Default"})
		self.assertEqual(numerals.get_mode("Administrator"), "Arabic-Indic")
		self.assertEqual(numerals.get_mode("Guest"), "Western")  # guests never carry a personal choice
		user_prefs.save({"numerals": "Default"})
		self.assertEqual(numerals.get_mode("Administrator"), "Western")

	def test_invalid_preference_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			user_prefs.save({"numerals": "Roman"})

	def test_jinja_helper_and_print_layouts_use_it(self):
		frappe.db.set_single_value("Rental Settings", "numerals", "Arabic-Indic")
		self.assertEqual(frappe.render_template("{{ show('RB-0042') }}", {}), "RB-٠٠٤٢")
		for html in (print_layouts.BOOKING_HTML, print_layouts.HANDOVER_HTML, print_layouts.CONTRACT_HTML):
			self.assertIn("show(doc.name)", html)

	def test_boot_carries_the_mode(self):
		from frappe_rental.www import rental

		frappe.db.set_single_value("Rental Settings", "numerals", "Arabic-Indic")
		self.assertEqual(rental.portal_boot()["numerals"], "Arabic-Indic")
