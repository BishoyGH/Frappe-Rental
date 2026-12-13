"""Approval requests over a limit (F175)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.contracts import approvals
from frappe_rental.tests.test_staff_alerts import staff_user


class TestApprovals(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Approval Request")
		frappe.db.set_single_value("Rental Settings", "refund_approval_threshold", 100)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_limit_and_roles(self):
		frappe.set_user(staff_user("Rental Agent"))
		self.assertFalse(approvals.needs_approval("Refund", 100))
		self.assertTrue(approvals.needs_approval("Refund", 100.5))
		self.assertFalse(approvals.needs_approval("Refund", 500, roles=["Rental Manager"]))
		self.assertTrue(approvals.needs_approval("Refund", 500))
		self.assertFalse(approvals.needs_approval("Discount", 500))  # no discount limit set
