"""Card surcharge (F068), guest profiles (F071), command palette (F092)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services import commands, guest_profiles, surcharge


class TestBatch3(FrappeTestCase):
	def test_surcharge_on_cards_only(self):
		self.assertEqual(surcharge.breakdown(200, "card", rate=3)["total"], 206)
		self.assertEqual(
			surcharge.breakdown(200, "cash", rate=3),
			{"amount": 200, "surcharge": 0.0, "total": 200, "percent": 0.0},
		)
		self.assertEqual(surcharge.breakdown(200, "card", rate=0)["surcharge"], 0)
		with self.assertRaises(frappe.ValidationError):
			surcharge.breakdown(200, "card", rate=101)
		with self.assertRaises(frappe.ValidationError):
			surcharge.breakdown(-1, "card", rate=3)

	def test_companions_round_trip(self):
		out = guest_profiles.save([{"full_name": " Sam ", "relation": "friend", "junk": 1}])
		self.assertEqual(out[0]["full_name"], "Sam")
		self.assertNotIn("junk", out[0])
		self.assertEqual(guest_profiles.get(), out)
		with self.assertRaises(frappe.ValidationError):
			guest_profiles.save([{"relation": "x"}])

	def test_commands_filtered_by_permission(self):
		self.assertEqual(commands.available()[0]["id"], "bookings")
		frappe.set_user("Guest")
		try:
			self.assertEqual(commands.available(), [])
		finally:
			frappe.set_user("Administrator")


class TestRefundApproval(FrappeTestCase):
	def test_threshold(self):
		from frappe_rental.services import deposits

		deposits.check_refund_approval(500, roles=["Rental Agent"], threshold=0)  # no limit set
		deposits.check_refund_approval(50, roles=["Rental Agent"], threshold=100)
		deposits.check_refund_approval(500, roles=["Rental Manager"], threshold=100)
		self.assertNotEqual(frappe.session.user, "Guest")
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				deposits.check_refund_approval(500, roles=["Rental Agent"], threshold=100)
		finally:
			frappe.set_user("Administrator")
