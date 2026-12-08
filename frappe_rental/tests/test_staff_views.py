"""Staff views (F091, F094, F100, F101, F105)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import staff_views
from frappe_rental.services.setup import demo


class TestStaffViews(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_today_board_lists_arrivals(self):
		name = demo.book(
			self.data["customers"][0],
			"Device",
			self.data["items"]["Device"],
			"2029-07-11 10:00",
			"2029-07-13 10:00",
		)
		board = staff_views.today_board("2029-07-11")
		self.assertIn(name, [r.name for r in board["arrivals"]])
		self.assertEqual(set(board), {"arrivals", "in_house", "departures", "unbilled_hours"})

	def test_activity_feed_filters_by_event(self):
		demo.book(
			self.data["customers"][0],
			"Device",
			self.data["items"]["Device"],
			"2029-08-11 10:00",
			"2029-08-13 10:00",
		)
		rows = staff_views.activity_feed(event="booking_confirmed")
		self.assertTrue(rows)
		self.assertTrue(all(r.event == "booking_confirmed" for r in rows))

	def test_saved_filters_round_trip(self):
		staff_views.save_filter("Rental Booking", "Mine", {"status": "Hold"})
		staff_views.save_filter("Rental Booking", "Mine", {"status": "Confirmed"})
		rows = staff_views.saved_filters("Rental Booking")
		self.assertEqual(rows, [{"name": "Mine", "filters": {"status": "Confirmed"}}])
		with self.assertRaises(frappe.ValidationError):
			staff_views.save_filter("User", "x", {})
		self.assertEqual(staff_views.delete_filter("Rental Booking", "Mine"), [])

	def test_home_layout_by_role(self):
		self.assertEqual(staff_views.home_layout()["home"], "dashboard")  # Administrator has every role

	def test_unit_360(self):
		unit = frappe.get_all("Rental Unit", pluck="name", limit=1)[0]
		out = staff_views.unit_360(unit)
		self.assertEqual(out["unit"].name, unit)
		self.assertIn("percent", out["utilisation"])
		with self.assertRaises(frappe.DoesNotExistError):
			staff_views.unit_360("no such unit")
