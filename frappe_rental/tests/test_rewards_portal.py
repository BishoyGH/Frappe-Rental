"""The customer-facing reward calls run as a plain portal user, who has no desk permission on the ledgers."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import credit as credit_api
from frappe_rental.api import gift_card, loyalty, referral
from frappe_rental.services.core import credit, gift_cards
from frappe_rental.tests.utils import make_customer


class TestRewardsPortal(FrappeTestCase):
	def portal_user(self):
		customer = make_customer()
		user = f"rewards-{frappe.generate_hash(length=6)}@example.com"
		frappe.get_doc(
			{"doctype": "User", "email": user, "first_name": "Portal", "send_welcome_email": 0}
		).insert()
		contact = frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Portal",
				"user": user,
				"email_ids": [{"email_id": user}],
				"links": [{"link_doctype": "Customer", "link_name": customer}],
			}
		)
		contact.insert(ignore_permissions=True)  # test fixture
		return customer, user

	def test_customer_redeems_a_gift_card_and_sees_their_credit(self):
		code = gift_cards.issue(60)
		customer, user = self.portal_user()
		frappe.set_user(user)
		try:
			self.assertEqual(gift_card.redeem_card(code)["balance"], 60)
			self.assertEqual(credit_api.balance()["balance"], 60)
			self.assertEqual(credit_api.statement()["entries"][0]["kind"], "Gift Card")
			self.assertTrue(referral.mine()["code"])  # creating the code needs no desk permission either
			self.assertIn("points", loyalty.balance())
		finally:
			frappe.set_user("Administrator")
		self.assertEqual(credit.balance(customer), 60)
