"""Daily digest (F112)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.operations import digest
from frappe_rental.services.setup import demo


class TestDigest(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def test_arrivals_listed_and_rendered(self):
		name = demo.book(
			self.data["customers"][0],
			"Device",
			self.data["items"]["Device"],
			"2029-05-11 10:00",
			"2029-05-13 10:00",
		)
		data = digest.build("2029-05-11")
		self.assertIn(name, [r["name"] for r in data["arrivals"]])
		self.assertIn(name, digest.render(data))
		self.assertEqual(digest.render({"arrivals": [], "departures": [], "overdue": []}), "")

	def test_off_by_default(self):
		frappe.db.set_single_value("Rental Settings", "daily_digest", 0)
		self.assertEqual(digest.send_daily("2029-05-11"), 0)
