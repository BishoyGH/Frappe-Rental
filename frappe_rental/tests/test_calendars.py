"""Extra calendars and Coptic and Egyptian events (F259, F260), preset icons and blurbs (F264)."""

from datetime import date

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.rental.presets import icons
from frappe_rental.rental.presets import industries as data
from frappe_rental.services.core import calendars
from frappe_rental.services.setup import industry_presets
from frappe_rental.tests.test_availability import make_type, make_unit


class TestCalendarMaths(FrappeTestCase):
	def test_coptic_known_dates(self):
		self.assertEqual(calendars.coptic(date(2023, 9, 12)), (1740, 1, 1))
		self.assertEqual(calendars.coptic(date(2024, 9, 11)), (1741, 1, 1))
		self.assertEqual(calendars.coptic(date(2025, 9, 11)), (1742, 1, 1))
		self.assertEqual(calendars.coptic(date(2026, 1, 7)), (1742, 4, 29))  # Christmas, 29 Koiak
		self.assertEqual(calendars.coptic(date(2023, 9, 11)), (1739, 13, 6))  # leap year: sixth day of Nasie

	def test_hijri_known_dates(self):
		self.assertEqual(calendars.hijri(date(2024, 3, 11)), (1445, 9, 1))
		self.assertEqual(calendars.hijri(date(2025, 3, 1)), (1446, 9, 1))

	def test_label_languages_and_modes(self):
		d = date(2025, 9, 11)
		self.assertEqual(calendars.label(d, "Coptic", "en"), "1 Thout 1742")
		self.assertEqual(calendars.label(d, "Coptic", "ar"), "1 توت 1742")
		self.assertEqual(calendars.label(d, "", "en"), "")
		self.assertEqual(calendars.label(d, "Both", "en").count(" / "), 1)

	def test_orthodox_easter(self):
		for year, expected in {2024: (5, 5), 2025: (4, 20), 2026: (4, 12), 2027: (5, 2)}.items():
			self.assertEqual(calendars.orthodox_easter(year), date(year, *expected))

	def test_events_follow_easter(self):
		by_key = {e["key"]: e for e in calendars.events_for(2025, overrides="")}
		self.assertEqual(by_key["easter"]["from_date"], date(2025, 4, 20))
		self.assertEqual(by_key["good_friday"]["from_date"], date(2025, 4, 18))
		self.assertEqual(by_key["sham_el_nessim"]["from_date"], date(2025, 4, 21))
		self.assertEqual(by_key["great_lent"]["from_date"], date(2025, 2, 24))
		self.assertEqual(by_key["great_lent"]["to_date"], date(2025, 4, 19))
		self.assertEqual(by_key["nativity_fast"]["from_date"], date(2024, 11, 25))
		self.assertEqual(by_key["coptic_christmas"]["from_date"], date(2025, 1, 7))

	def test_overrides_replace_a_date(self):
		text = "# comment\neaster 2025 = 2025-04-27\nschool_term_1 2025 = 2025-09-27..2026-01-22"
		by_key = {e["key"]: e for e in calendars.events_for(2025, overrides=text)}
		self.assertEqual(by_key["easter"]["from_date"], date(2025, 4, 27))
		self.assertTrue(by_key["easter"]["overridden"])
		self.assertEqual(by_key["school_term_1"]["to_date"], date(2026, 1, 22))
		self.assertFalse(by_key["good_friday"]["overridden"])

	def test_bad_overrides_are_rejected(self):
		for text in ("easter = 2025-01-01", "nope 2025 = 2025-01-01", "easter 2025 = not-a-date"):
			with self.assertRaises(frappe.ValidationError):
				calendars.events_for(2025, overrides=text)

	def test_year_range(self):
		with self.assertRaises(frappe.ValidationError):
			calendars.events_for(2150, overrides="")


class TestCalendarImports(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_setup_complete()

	def test_seasons_import_is_idempotent_and_filters_kinds(self):
		first = calendars.import_as_seasons(2031, ["holiday"])
		self.assertTrue(first["created"])
		again = calendars.import_as_seasons(2031, ["holiday"])
		self.assertEqual(again["created"], [])
		self.assertEqual(again["skipped"], len(first["created"]))

	def test_block_closing_days_is_idempotent(self):
		make_type("T259 Hall")
		_, unit = make_unit("T259 Hall")
		first = calendars.block_closing_days(2031, ["easter"], [unit])
		self.assertEqual((first["created"], first["skipped"]), (1, 0))
		second = calendars.block_closing_days(2031, ["easter"], [unit])
		self.assertEqual((second["created"], second["skipped"]), (0, 1))
		with self.assertRaises(frappe.ValidationError):
			calendars.block_closing_days(2031, [], [unit])

	def test_mode_from_settings_and_user_choice(self):
		frappe.db.set_single_value("Rental Settings", "extra_calendar", "Coptic")
		self.assertEqual(calendars.get_mode(), "Coptic")
		self.assertIn("Thout", calendars.date_with_calendar("2025-09-11"))
		from frappe_rental.services.core import user_prefs

		user_prefs.save({"extra_calendar": "None"})
		self.assertEqual(calendars.get_mode(), "")
		self.assertEqual(calendars.date_with_calendar("2025-09-11"), "2025-09-11")
		user_prefs.save({"extra_calendar": "Hijri"})
		self.assertEqual(calendars.get_mode(), "Hijri")
		user_prefs.save({"extra_calendar": "Default"})
		self.assertEqual(calendars.get_mode(), "Coptic")
		with self.assertRaises(frappe.ValidationError):
			user_prefs.save({"extra_calendar": "Mayan"})


class TestPresetIcons(FrappeTestCase):
	def test_every_category_and_archetype_has_an_icon(self):
		for _name, category, archetype, _f, _o in data.INDUSTRIES:
			self.assertIn(category, icons.CATEGORY_ICONS)
			self.assertIn(archetype, icons.ARCHETYPE_ICONS)
		self.assertEqual(icons.icon_for("Nope", "nope"), icons.DEFAULT_ICON)
		self.assertEqual(icons.icon_for("Vehicles", "gear_day", "star"), "star")

	def test_catalogue_rows_carry_icon_and_blurb(self):
		rows = industry_presets.catalogue()
		self.assertTrue(rows)
		for row in rows:
			self.assertTrue(row["icon"])
			self.assertGreaterEqual(len(row["blurb"]), 4)
		car = next(r for r in rows if r["name"] == "Car Rental")
		self.assertIn("Priced per day.", car["blurb"])
