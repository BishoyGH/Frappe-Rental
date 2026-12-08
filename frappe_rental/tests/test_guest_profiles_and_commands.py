"""Guest profiles (F071), command palette (F092)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import guest_profiles
from frappe_rental.services.setup import commands


class TestGuestProfilesAndCommands(FrappeTestCase):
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
		from frappe_rental.services.core import deposits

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
