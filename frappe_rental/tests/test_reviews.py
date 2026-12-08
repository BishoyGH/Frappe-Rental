import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import review as api
from frappe_rental.services.core import public_site, reviews
from frappe_rental.services.setup import demo
from frappe_rental.tests.utils import make_customer


class TestReviews(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()
		cls.item = cls.data["items"]["Device"]

	def returned_booking(self, start, end, status="Returned"):
		customer = make_customer()
		booking = demo.book(customer, "Device", self.item, start, end)
		frappe.db.set_value("Rental Booking", booking, "status", status)
		return customer, booking

	def as_customer(self, customer):
		user = "test-review@example.com"
		if not frappe.db.exists("User", user):
			frappe.get_doc(
				{"doctype": "User", "email": user, "first_name": "Reviewer", "send_welcome_email": 0}
			).insert()
		if not frappe.db.exists("Dynamic Link", {"parenttype": "Contact", "link_name": customer}):
			contact = frappe.get_doc(
				{
					"doctype": "Contact",
					"first_name": "Reviewer",
					"user": user,
					"email_ids": [{"email_id": user}],
					"links": [{"link_doctype": "Customer", "link_name": customer}],
				}
			)
			contact.insert(ignore_permissions=True)  # test fixture
		return user

	def test_review_needs_returned_booking_and_is_once(self):
		customer, booking = self.returned_booking("2029-11-03 10:00", "2029-11-05 10:00", "Confirmed")
		user = self.as_customer(customer)
		frappe.set_user(user)
		try:
			with self.assertRaises(frappe.ValidationError):
				reviews.submit(booking, 5, "too early")
			frappe.db.set_value("Rental Booking", booking, "status", "Returned")
			name = reviews.submit(booking, 4, "Good kit", "Nice")
			self.assertEqual(frappe.db.get_value(reviews.DOCTYPE, name, "status"), "Pending")
			with self.assertRaises(frappe.ValidationError):
				reviews.submit(booking, 5)
			with self.assertRaises(frappe.ValidationError):
				reviews.submit(booking, 9)
		finally:
			frappe.set_user("Administrator")

	def test_someone_elses_booking_is_not_found(self):
		_other, booking = self.returned_booking("2029-11-10 10:00", "2029-11-12 10:00")
		customer = make_customer()
		frappe.set_user(self.as_customer(customer))
		try:
			with self.assertRaises(frappe.DoesNotExistError):
				reviews.submit(booking, 5)
		finally:
			frappe.set_user("Administrator")

	def test_moderation_controls_what_the_page_shows(self):
		before = reviews.summary(self.item)["count"]
		customer, booking = self.returned_booking("2029-11-15 10:00", "2029-11-17 10:00")
		doc = frappe.get_doc(
			{
				"doctype": reviews.DOCTYPE,
				"booking": booking,
				"rating": 5,
				"comment": "Great",
				"title": "Loved it",
			}
		).insert()
		self.assertEqual(reviews.summary(self.item)["count"], before)  # pending is hidden
		self.assertIn(doc.name, [r["name"] for r in api.pending()])
		api.moderate_review(doc.name, 1, "Thank you")
		shown = reviews.summary(self.item)
		self.assertEqual(shown["count"], before + 1)
		mine = next(r for r in shown["reviews"] if r["comment"] == "Great")
		self.assertEqual(mine["reply"], "Thank you")
		self.assertNotIn(customer, mine["name"])  # first name and initial only
		ctx = public_site.item_context(frappe.get_doc("Rental Item", self.item))
		self.assertEqual(ctx["reviews"]["count"], before + 1)
		api.moderate_review(doc.name, 0)
		self.assertEqual(reviews.summary(self.item)["count"], before)

	def test_average(self):
		item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": "Review avg item",
				"rental_type": "Device",
				"location": demo.LOCATION,
				"rate_card": "Demo Device Daily",
			}
		).insert()
		self.assertEqual(reviews.summary(item.name), {"average": 0, "count": 0, "reviews": []})

	def test_portal_detail_offers_the_review_form_once(self):
		from frappe_rental.services.core import portal

		customer, booking = self.returned_booking("2029-11-20 10:00", "2029-11-22 10:00")
		frappe.db.set_value("Rental Booking", booking, "docstatus", 1)
		frappe.set_user(self.as_customer(customer))
		try:
			self.assertTrue(portal.detail(booking)["can_review"])
			reviews.submit(booking, 5, "Great")
			out = portal.detail(booking)
			self.assertFalse(out["can_review"])
			self.assertEqual((out["review"]["rating"], out["review"]["status"]), (5, "Pending"))
		finally:
			frappe.set_user("Administrator")
