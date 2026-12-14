"""E07: coverage for seasons (calendar editor, holiday import) and stay rules (turnover days, stay limits)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import seasons, stay_rules


class TestSeasons(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_setup_complete()

	def test_save_and_list(self):
		name = seasons.save({"season_name": "E07 Summer", "from_date": "2027-06-01", "to_date": "2027-08-31"})
		self.assertIn(name, [s.name for s in seasons.listing()])

	def test_save_rejects_blank_name_and_backwards_dates(self):
		with self.assertRaises(frappe.ValidationError):
			seasons.save({"season_name": " ", "from_date": "2027-06-01", "to_date": "2027-06-02"})
		with self.assertRaises(frappe.ValidationError):
			seasons.save({"season_name": "E07 Bad", "from_date": "2027-06-02", "to_date": "2027-06-01"})

	def test_import_holidays_is_idempotent(self):
		holiday_list = frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": "E07 Holidays",
				"from_date": "2027-01-01",
				"to_date": "2027-12-31",
				"holidays": [{"holiday_date": "2027-05-01", "description": "Labour Day"}],
			}
		).insert()
		self.assertIn(holiday_list.name, seasons.holiday_lists())
		first = seasons.import_holidays(holiday_list.name, prefix="E07 ")
		second = seasons.import_holidays(holiday_list.name, prefix="E07 ")
		self.assertEqual(len(first["created"]), 1)
		self.assertEqual((second["created"], second["skipped"]), ([], 1))


class TestStayRules(FrappeTestCase):
	def test_parse(self):
		self.assertEqual(stay_rules.parse("mon; Tue ,sat"), {"Mon", "Tue", "Sat"})
		self.assertEqual(stay_rules.parse(None), set())
		with self.assertRaises(frappe.ValidationError):
			stay_rules.parse("Funday")

	def test_limits_use_the_strictest_matching_row(self):
		rtype = frappe._dict(
			stay_rules=[
				frappe._dict(
					from_date="2027-07-01", to_date="2027-08-31", arrival_day=None, min_days=3, max_days=14
				),
				frappe._dict(from_date=None, to_date=None, arrival_day="Sat", min_days=7, max_days=10),
			]
		)
		self.assertEqual(stay_rules.limits_for(rtype, "2027-07-03"), (7, 10))  # a Saturday in season
		self.assertEqual(stay_rules.limits_for(rtype, "2027-07-05"), (3, 14))  # a Monday in season
		self.assertEqual(stay_rules.limits_for(rtype, "2027-09-01"), (0, 0))  # out of season, not a Saturday

	def test_validate_type_rejects_bad_rows(self):
		def check(**row):
			base = dict(min_days=0, max_days=0, from_date=None, to_date=None)
			base.update(row)
			rtype = frappe._dict(arrival_days="", departure_days="", stay_rules=[frappe._dict(base)])
			with self.assertRaises(frappe.ValidationError):
				stay_rules.validate_type(rtype)

		check(min_days=-1)
		check(min_days=5, max_days=2)
		check(from_date="2027-02-01", to_date="2027-01-01")
