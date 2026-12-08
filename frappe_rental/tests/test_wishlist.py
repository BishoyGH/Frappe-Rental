"""Wishlist and compare (F073) and booking calendar invite (F119)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import booking_ics, wishlist
from frappe_rental.services.setup import demo


class TestWishlist(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()
		cls.item = cls.data["items"]["Device"]
		frappe.db.set_value("Rental Item", cls.item, "is_published", 1)

	def test_toggle_and_compare(self):
		self.assertEqual(wishlist.toggle(self.item)["saved"], True)
		self.assertEqual(wishlist.get(), [self.item])
		rows = wishlist.compare()
		self.assertEqual([r["name"] for r in rows], [self.item])
		self.assertEqual(wishlist.toggle(self.item)["saved"], False)
		self.assertEqual(wishlist.get(), [])

	def test_unknown_item_refused(self):
		with self.assertRaises(frappe.DoesNotExistError):
			wishlist.toggle("no such item")

	def test_booking_ics(self):
		name = demo.book(
			self.data["customers"][0], "Device", self.item, "2029-06-11 10:00", "2029-06-13 10:00"
		)
		text = booking_ics.booking_ics(frappe.get_doc("Rental Booking", name), "Rental; a, b")
		self.assertIn(f"UID:{name}@frappe-rental", text)
		self.assertIn("DTSTART:20290611T100000Z", text)
		self.assertIn("SUMMARY:Rental\\; a\\, b", text)
