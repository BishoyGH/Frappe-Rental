"""seasons and holiday import (F037), price suggestions (F245), permissions of the pricing APIs."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import demand_pricing as api
from frappe_rental.services.core import demand_pricing
from frappe_rental.tests.test_staff_alerts import staff_user


class TestSeasonsAndDemandPricing(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_season_save_and_holiday_import_is_idempotent(self):
		holiday_list = frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": "U37 Holidays",
				"from_date": "2027-01-01",
				"to_date": "2027-12-31",
				"holidays": [
					{"holiday_date": "2027-03-10", "description": "U37 Spring Day"},
					{"holiday_date": "2027-05-01", "description": "U37 Labour Day"},
				],
			}
		).insert()
		self.assertIn(holiday_list.name, api.season_list()["holiday_lists"])
		first = api.import_holidays(holiday_list.name, "H: ")
		self.assertEqual(len(first["created"]), 2)
		self.assertIn("H: U37 Spring Day 2027-03-10", first["created"])
		again = api.import_holidays(holiday_list.name, "H: ")
		self.assertEqual((again["created"], again["skipped"]), ([], 2))
		season = frappe.get_doc("Rental Season", first["created"][0])
		self.assertEqual(str(season.from_date), str(season.to_date))
		name = api.save_season("U37 Summer", "2027-06-01", "2027-08-31")["name"]
		self.assertIn(name, [r["name"] for r in api.season_list()["rows"]])
		with self.assertRaises(frappe.ValidationError):
			api.save_season("U37 Backwards", "2027-08-31", "2027-06-01")
		with self.assertRaises(frappe.ValidationError):
			api.save_season(" ", "2027-06-01", "2027-06-02")

	def test_price_suggestions_follow_utilisation(self):
		rows = api.price_suggestions("2027-02-01", 2)
		for row in rows:
			self.assertIn(row["action"], ("raise", "lower", "keep"))
			self.assertTrue(0 <= row["utilisation"] <= 100)
		self.assertEqual(len(rows), 2 * frappe.db.count("Rental Type"))
		with self.assertRaises((ValueError, frappe.ValidationError)):
			api.price_suggestions("not a date")
		# a type with no units counts as idle: lower, never an error
		self.assertEqual(demand_pricing.utilisation("No such type", *self._window()), 0)

	def _window(self):
		from datetime import datetime

		return datetime(2027, 2, 1), datetime(2027, 2, 8)

	def test_demand_pricing_needs_the_right_role(self):
		agent = staff_user("Rental Agent")
		frappe.set_user(agent)
		self.assertFalse(api.demand_rules()["can_edit"])
		self.assertFalse(api.season_list()["can_edit"])
		for call in (
			lambda: api.save_occupancy_rule("Sneaky", 50, 10),
			lambda: api.save_agreement("Sneaky", 10, customer="x"),
			lambda: api.toggle_demand_rule("occupancy", "x", 0),
			lambda: api.save_season("Sneaky", "2027-01-01", "2027-01-02"),
			lambda: api.import_holidays("x"),
		):
			with self.assertRaises(frappe.PermissionError):
				call()
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.demand_rules()
		with self.assertRaises(frappe.PermissionError):
			api.price_suggestions()
