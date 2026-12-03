from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from frappe_rental.api import quote as api
from frappe_rental.services import demo, quotes
from frappe_rental.tests.utils import make_customer


class TestQuotes(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()
		cls.item = cls.data["items"]["Device"]

	def quote(self, start="2029-10-03 10:00", end="2029-10-05 10:00", **kw):
		return api.create_quote(make_customer(), self.item, start, end, **kw)["quote"]

	def test_send_prices_and_holds_until_last_day(self):
		name = self.quote(valid_days=5)
		sent = quotes.send(name)
		booking = frappe.get_doc("Rental Booking", sent["booking"])
		self.assertEqual((booking.status, booking.docstatus), ("Hold", 0))
		self.assertEqual(sent["total"], booking.grand_total)
		self.assertGreater(sent["total"], 0)
		self.assertEqual(str(booking.hold_expires_on)[:10], str(add_days(today(), 5)))
		with self.assertRaises(frappe.ValidationError):
			quotes.send(name)  # already sent

	def test_hold_blocks_the_units_until_declined(self):
		n = frappe.db.count("Rental Unit", {"rental_item": self.item})
		names = [self.quote("2029-10-10 10:00", "2029-10-12 10:00") for _ in range(n)]
		for name in names:
			quotes.send(name)
		with self.assertRaises(frappe.ValidationError):
			quotes.send(self.quote("2029-10-10 10:00", "2029-10-12 10:00"))  # nothing free
		quotes.decline(names[0])
		self.assertEqual(frappe.db.get_value(quotes.DOCTYPE, names[0], "status"), "Declined")
		self.assertTrue(quotes.send(self.quote("2029-10-10 10:00", "2029-10-12 10:00")))

	def test_accept_confirms_the_booking(self):
		name = self.quote("2029-10-20 10:00", "2029-10-22 10:00")
		sent = quotes.send(name)
		result = quotes.accept(name)
		self.assertEqual(result["status"], "Confirmed")
		self.assertEqual(frappe.db.get_value(quotes.DOCTYPE, name, "status"), "Converted")
		self.assertEqual(frappe.db.get_value("Rental Booking", sent["booking"], "docstatus"), 1)
		with self.assertRaises(frappe.ValidationError):
			quotes.accept(name)

	def test_expiry_releases_the_hold(self):
		name = self.quote("2029-10-25 10:00", "2029-10-27 10:00", valid_days=1)
		booking = quotes.send(name)["booking"]
		frappe.db.set_value(quotes.DOCTYPE, name, "valid_until", add_days(today(), -1))
		self.assertGreaterEqual(quotes.expire(), 1)
		self.assertEqual(frappe.db.get_value(quotes.DOCTYPE, name, "status"), "Expired")
		self.assertEqual(frappe.db.get_value("Rental Booking", booking, "status"), "Cancelled")
		with self.assertRaises(frappe.ValidationError):
			quotes.accept(name)

	def test_validation(self):
		with self.assertRaises(frappe.ValidationError):
			self.quote("2029-10-05 10:00", "2029-10-03 10:00")
		with self.assertRaises(frappe.ValidationError):
			self.quote(valid_days=400)

	@patch("frappe.sendmail")
	def test_listing_and_email_to_the_customer(self, sent_mail):
		customer = make_customer()
		frappe.db.set_value("Customer", customer, "email_id", "quote-mail@example.com")
		name = api.create_quote(customer, self.item, "2029-12-03 10:00", "2029-12-05 10:00")["quote"]
		self.assertIn(name, [r["name"] for r in api.listing("Draft")])
		quotes.send(name)
		self.assertNotIn(name, [r["name"] for r in api.listing("Draft")])
		self.assertEqual(sent_mail.call_args.kwargs["recipients"], ["quote-mail@example.com"])
