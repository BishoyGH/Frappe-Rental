"""Pre-arrival and review request messages (F115, F116)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date

from frappe_rental.services.core import guest_notices
from frappe_rental.services.setup import demo


class TestGuestNotices(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def book(self, start, end):
		return demo.book(
			self.data["customers"][0], "Device", self.data["items"]["Device"], start, end, confirm=True
		)

	def count(self, name, event):
		return frappe.db.count("Rental Event Log", {"reference_name": name, "event": event})

	def test_pre_arrival_fires_once_the_day_before(self):
		name = self.book("2029-03-11 10:00", "2029-03-13 10:00")
		self.assertEqual(guest_notices.pre_arrival("2029-03-09"), 0)
		self.assertGreaterEqual(guest_notices.pre_arrival("2029-03-10"), 1)
		self.assertEqual(self.count(name, "pre_arrival"), 1)
		guest_notices.pre_arrival("2029-03-10")
		self.assertEqual(self.count(name, "pre_arrival"), 1)

	def test_review_request_a_day_after_return(self):
		name = self.book("2029-04-11 10:00", "2029-04-13 10:00")
		frappe.get_doc(
			{
				"doctype": "Rental Event Log",
				"event": "returned",
				"reference_doctype": "Rental Booking",
				"reference_name": name,
				"event_key": f"returned:Rental Booking:{name}:t",
			}
		).insert(ignore_permissions=True)
		self.assertEqual(guest_notices.review_requests(), 0)  # returned just now
		later = add_to_date(frappe.utils.now_datetime(), days=2)
		self.assertEqual(guest_notices.review_requests(later), 1)
		self.assertEqual(guest_notices.review_requests(later), 0)
		self.assertEqual(self.count(name, "review_requested"), 1)
