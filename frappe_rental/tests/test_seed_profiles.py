"""Seed data profiles (F204)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.setup import seed_profiles


class TestSeedProfiles(FrappeTestCase):
	def setUp(self):
		# an earlier real run (outside tests) commits its rows: start from none
		for name in frappe.get_all(
			"Rental Booking", filters={"customer": ["like", "Seed Customer%"]}, pluck="name"
		):
			frappe.delete_doc("Rental Booking", name, force=True)

	def test_unknown_profile_and_listing(self):
		with self.assertRaises(frappe.ValidationError):
			seed_profiles.seed("enormous")
		with self.assertRaises(frappe.ValidationError):
			seed_profiles.seed("hotel", -1)
		self.assertEqual([p["name"] for p in seed_profiles.profiles()], list(seed_profiles.PROFILES))

	def test_load_profile_is_repeatable(self):
		out = seed_profiles.seed("load", 3)
		self.assertEqual((out["units"], out["bookings"]), (1, 3))
		customers = frappe.get_all("Customer", filters={"customer_name": ["like", "Seed Customer 00000%"]})
		self.assertGreaterEqual(len(customers), 3)
		again = seed_profiles.seed("load", 3)
		self.assertEqual(again["bookings"], 0)  # nothing is booked twice

	def test_hotel_profile_books_guests(self):
		out = seed_profiles.seed("hotel", 4)
		self.assertGreater(out["bookings"], 0)
		self.assertLessEqual(out["bookings"], 4)
		self.assertTrue(frappe.db.exists("Rental Booking", {"location": seed_profiles.LOCATION}))
