import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import referral as api
from frappe_rental.services.core import credit, referrals
from frappe_rental.services.setup import demo
from frappe_rental.tests.utils import make_customer


class TestReferrals(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def setUp(self):
		self.old = frappe.db.get_single_value("Rental Settings", "referral_reward")
		frappe.db.set_single_value("Rental Settings", "referral_reward", 25)
		self.referrer = make_customer()
		self.friend = make_customer()

	def tearDown(self):
		frappe.db.set_single_value("Rental Settings", "referral_reward", self.old)

	def book(self, customer):
		return demo.book(
			customer, "Device", self.data["items"]["Device"], "2029-08-03 10:00", "2029-08-05 10:00"
		)

	def test_code_is_stable_and_unique(self):
		code = referrals.code_for(self.referrer)
		self.assertEqual(referrals.code_for(self.referrer), code)
		self.assertNotEqual(referrals.code_for(self.friend), code)

	def test_reward_paid_once_on_first_return(self):
		code = referrals.code_for(self.referrer)
		referrals.apply(code.lower(), self.friend)
		booking = self.book(self.friend)
		self.assertEqual(referrals.reward_for_booking(booking), 25)
		self.assertEqual(referrals.reward_for_booking(booking), 0)
		self.assertEqual(credit.balance(self.referrer), 25)
		summary = referrals.summary(self.referrer)
		self.assertEqual((summary["earned"], len(summary["referred"])), (25, 1))

	def test_refused_cases(self):
		code = referrals.code_for(self.referrer)
		with self.assertRaises(frappe.ValidationError):
			referrals.apply(code, self.referrer)  # self
		with self.assertRaises(frappe.ValidationError):
			referrals.apply("NOSUCHCD", self.friend)
		referrals.apply(code, self.friend)
		with self.assertRaises(frappe.ValidationError):
			referrals.apply(referrals.code_for(make_customer()), self.friend)  # second referrer
		renter = make_customer()
		self.book(renter)
		with self.assertRaises(frappe.ValidationError):
			referrals.apply(code, renter)  # has already rented
		frappe.db.set_single_value("Rental Settings", "referral_reward", 0)
		with self.assertRaises(frappe.ValidationError):
			referrals.apply(code, make_customer())  # referrals off

	def test_api(self):
		self.assertEqual(api.mine(self.referrer)["reward"], 25)
		friend = make_customer()
		self.assertTrue(api.apply_code(referrals.code_for(self.referrer), friend)["referral"])
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.mine()
		finally:
			frappe.set_user("Administrator")
