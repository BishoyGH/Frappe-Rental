"""Availability search cache (F181): hits, invalidation, prices stay live."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import availability, search, search_cache
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests.utils import make_customer


def make(doctype, key, name, **kw):
	if not frappe.db.exists(doctype, name):
		frappe.get_doc({"doctype": doctype, key: name, **kw}).insert()
	return name


class TestSearchCache(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = ensure_setup_complete()
		create_defaults()
		cur = frappe.db.get_value("Company", company, "default_currency")
		make(
			"Rental Rate Card",
			"card_name",
			"T181 Card",
			currency=cur,
			rates=[{"time_unit": "Hour", "rate": 10}],
		)
		make("Rental Type", "type_name", "T181 Type", mode="Resource", time_unit="Hour")
		cls.item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"T181 {random_string(6)}",
				"rental_type": "T181 Type",
				"rate_card": "T181 Card",
			}
		).insert()
		cls.unit = frappe.get_doc(
			{
				"doctype": "Rental Unit",
				"unit_name": f"T181 U {random_string(5)}",
				"rental_item": cls.item.name,
			}
		).insert()
		cls.customer = make_customer()

	def run_search(self, day="2102-03-01"):
		return search.search(
			f"{day} 10:00:00", f"{day} 14:00:00", rental_item=self.item.name, with_price=False
		)

	def test_second_identical_search_does_not_touch_the_database(self):
		self.run_search()
		with patch.object(search, "_candidate_units", wraps=search._candidate_units) as spy:
			again = self.run_search()
		self.assertEqual(spy.call_count, 0)
		self.assertEqual([r["rental_unit"] for r in again], [self.unit.name])

	def test_a_booking_invalidates_the_cached_answer(self):
		day = "2102-04-01"
		self.assertEqual(len(self.run_search(day)), 1)
		doc = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": self.customer,
				"rental_type": "T181 Type",
				"from_datetime": f"{day} 10:00:00",
				"to_datetime": f"{day} 14:00:00",
				"lines": [{"rental_item": self.item.name, "rental_unit": self.unit.name}],
			}
		).insert()
		from frappe_rental.services.core import lifecycle

		lifecycle.place_hold(doc)
		self.assertEqual(self.run_search(day), [])
		lifecycle.cancel(frappe.get_doc("Rental Booking", doc.name))
		self.assertEqual(len(self.run_search(day)), 1)

	def test_release_and_unit_changes_bump_the_generation(self):
		before = search_cache.generation()
		availability.release("Rental Booking", "NOPE")  # nothing released: no bump
		self.assertEqual(search_cache.generation(), before)
		self.unit.db_set("status", self.unit.status)
		unit = frappe.get_doc("Rental Unit", self.unit.name)
		unit.save()
		self.assertGreater(search_cache.generation(), before)

	def test_different_questions_do_not_share_an_answer(self):
		a = self.run_search("2102-05-01")
		b = search.search(
			"2102-05-01 10:00:00", "2102-05-01 14:00:00", rental_item=self.item.name, qty=5, with_price=False
		)
		self.assertEqual(len(a), 1)
		self.assertEqual(b, [])

	def test_prices_are_live_even_when_units_are_cached(self):
		args = ("2102-06-01 10:00:00", "2102-06-01 12:00:00")
		first = search.search(*args, rental_item=self.item.name)
		self.assertEqual(first[0]["price"], 20)
		card = frappe.get_doc("Rental Rate Card", "T181 Card")
		card.rates[0].rate = 15
		card.save()
		second = search.search(*args, rental_item=self.item.name)
		self.assertEqual(second[0]["price"], 30)
		card.rates[0].rate = 10
		card.save()

	def test_redis_failure_falls_back_to_a_plain_search(self):
		with patch.object(frappe.cache, "get", side_effect=ConnectionError("down")):
			self.assertEqual(len(self.run_search("2102-07-01")), 1)
