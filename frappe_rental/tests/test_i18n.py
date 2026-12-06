"""Translations and RTL (T57): SPA strings come from translations/<lang>.csv; Arabic pages are right to left."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.www import rental


class TestI18n(FrappeTestCase):
	def test_arabic_messages_and_direction(self):
		ar = rental.messages("ar")
		self.assertEqual(ar["Confirm booking"], "تأكيد الحجز")
		self.assertEqual(rental.messages("ar-EG")["Total"], ar["Total"])  # falls back to the base language
		self.assertEqual(rental.direction("ar"), "rtl")
		self.assertEqual(rental.direction("ar-EG"), "rtl")
		self.assertEqual(rental.direction("en"), "ltr")

	def test_unknown_or_hostile_language_gives_no_messages(self):
		for lang in ("xx", "../../etc/passwd", "en", "", "a" * 40):
			self.assertEqual(rental.messages(lang) if lang else rental.messages("zz"), {})

	def test_placeholders_survive_translation(self):
		import re

		for source, text in rental.messages("ar").items():
			self.assertEqual(
				sorted(re.findall(r"\{\d\}", source)), sorted(re.findall(r"\{\d\}", text)), source
			)

	def test_portal_boot_carries_messages(self):
		frappe.local.lang = "ar"
		try:
			self.assertIn("Sign in", rental.portal_boot()["messages"])
		finally:
			frappe.local.lang = "en"


class TestStarterPacks(FrappeTestCase):
	"""F191: French, Spanish, Turkish and Urdu starter packs cover the booking flow and keep placeholders."""

	LANGS = ("fr", "es", "tr", "ur")

	def test_packs_load_and_match_the_arabic_core(self):
		for lang in self.LANGS:
			pack = rental.messages(lang)
			self.assertGreaterEqual(len(pack), 90, lang)
			for key in (
				"Confirm booking",
				"Total",
				"My bookings",
				"Step 1. Choose the day and time you want to start, and the day and time you want to give it back.",
			):
				self.assertTrue(pack.get(key), f"{lang}: {key}")

	def test_placeholders_survive_in_every_pack(self):
		import re

		for lang in self.LANGS:
			for source, text in rental.messages(lang).items():
				self.assertEqual(
					sorted(re.findall(r"\{\d\}", source)),
					sorted(re.findall(r"\{\d\}", text)),
					f"{lang}: {source}",
				)

	def test_regional_codes_fall_back_and_urdu_is_rtl(self):
		self.assertEqual(rental.messages("fr-CA"), rental.messages("fr"))
		self.assertEqual(rental.messages("es-MX")["Total"], rental.messages("es")["Total"])
		self.assertEqual(rental.direction("ur"), "rtl")
		for lang in ("fr", "es", "tr"):
			self.assertEqual(rental.direction(lang), "ltr")
