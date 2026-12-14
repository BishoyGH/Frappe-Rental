"""The deposit refund approval limit."""

import frappe
from frappe.tests.utils import FrappeTestCase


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
