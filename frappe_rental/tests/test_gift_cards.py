import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from frappe_rental.api import gift_card as api
from frappe_rental.services.core import credit, gift_cards
from frappe_rental.tests.utils import make_customer


class TestGiftCards(FrappeTestCase):
	def setUp(self):
		self.customer = make_customer()

	def test_issue_and_redeem_once(self):
		code = gift_cards.issue(200)
		self.assertRegex(code, r"^[A-Z0-9]{4}(-[A-Z0-9]{4}){2}$")
		result = gift_cards.redeem(code.lower(), self.customer)  # codes are case-insensitive
		self.assertEqual(result["balance"], 200)
		self.assertEqual(frappe.db.get_value(gift_cards.DOCTYPE, code, "status"), "Redeemed")
		with self.assertRaises(frappe.ValidationError):
			gift_cards.redeem(code, self.customer)
		self.assertEqual(credit.balance(self.customer), 200)

	def test_unknown_expired_and_cancelled(self):
		with self.assertRaises(frappe.ValidationError):
			gift_cards.redeem("NOPE-NOPE-NOPE", self.customer)
		code = gift_cards.issue(50, expires_on=add_days(today(), 5))
		frappe.db.set_value(gift_cards.DOCTYPE, code, "expires_on", add_days(today(), -1))
		with self.assertRaises(frappe.ValidationError):
			gift_cards.redeem(code, self.customer)
		self.assertEqual(frappe.db.get_value(gift_cards.DOCTYPE, code, "status"), "Expired")
		other = gift_cards.issue(10)
		gift_cards.cancel(other)
		with self.assertRaises(frappe.ValidationError):
			gift_cards.redeem(other, self.customer)

	def test_expire_job_and_validation(self):
		code = gift_cards.issue(30, expires_on=add_days(today(), 1))
		frappe.db.set_value(gift_cards.DOCTYPE, code, "expires_on", add_days(today(), -2))
		self.assertGreaterEqual(gift_cards.expire(), 1)
		with self.assertRaises(frappe.ValidationError):
			gift_cards.issue(0)
		with self.assertRaises(frappe.ValidationError):
			gift_cards.issue(10, expires_on=add_days(today(), -3))

	def test_api_staff_issue_and_redeem(self):
		code = api.issue_card(75)["code"]
		self.assertEqual(api.redeem_card(code, self.customer)["balance"], 75)
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.redeem_card(code)
		finally:
			frappe.set_user("Administrator")

	def test_listing_filters_by_status(self):
		code = gift_cards.issue(25)
		self.assertIn(code, [r["code"] for r in api.listing("Active")])
		self.assertNotIn(code, [r["code"] for r in api.listing("Redeemed")])
