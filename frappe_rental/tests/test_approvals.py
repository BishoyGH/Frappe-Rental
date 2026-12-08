"""Approval requests over a limit (F175)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import approvals as api
from frappe_rental.services.contracts import approvals
from frappe_rental.services.core import deposits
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

	def test_request_decide_and_cover_one_refund(self):
		agent = staff_user("Rental Agent")
		manager = staff_user("Rental Manager")
		frappe.set_user(agent)
		for bad in (
			{"kind": "Gift", "amount": 5, "reason": "x"},
			{"kind": "Refund", "amount": 0, "reason": "x"},
			{"kind": "Refund", "amount": 150, "reason": " "},
		):
			with self.assertRaises(frappe.ValidationError):
				api.request_approval(**bad)
		name = api.request_approval("Refund", 150, "Guest left early", "Rental Deposit", "RDEP-X")["name"]
		with self.assertRaises(frappe.ValidationError):  # same request twice
			api.request_approval("Refund", 150, "again", "Rental Deposit", "RDEP-X")
		with self.assertRaises(frappe.PermissionError):  # not an approver
			api.decide_approval(name, 1)
		with self.assertRaises(frappe.PermissionError):  # nothing to refund yet
			deposits.check_refund_approval(150, roles=["Rental Agent"], deposit="RDEP-X")

		frappe.set_user(manager)
		self.assertTrue(api.approval_list()["can_decide"])
		self.assertEqual(api.approval_list()["rows"][0]["status"], "Pending")
		with self.assertRaises(frappe.ValidationError):
			api.decide_approval(name, 0)  # rejecting needs a reason
		self.assertEqual(api.decide_approval(name, 1, "ok")["status"], "Approved")
		with self.assertRaises(frappe.ValidationError):
			api.decide_approval(name, 1)

		frappe.set_user(agent)
		deposits.check_refund_approval(150, roles=["Rental Agent"], deposit="RDEP-X")  # covered, now used
		self.assertEqual(frappe.db.get_value("Rental Approval Request", name, "status"), "Used")
		with self.assertRaises(frappe.PermissionError):  # one approval covers one refund
			deposits.check_refund_approval(150, roles=["Rental Agent"], deposit="RDEP-X")

	def test_approval_covers_only_its_amount_and_requester(self):
		agent, other = staff_user("Rental Agent"), staff_user("Rental Agent")
		frappe.set_user(agent)
		name = api.request_approval("Refund", 120, "Damaged goods", "Rental Deposit", "RDEP-Y")["name"]
		frappe.set_user("Administrator")
		api.decide_approval(name, 1)
		self.assertEqual(approvals.is_approved("Refund", 120, "Rental Deposit", "RDEP-Y", agent), name)
		self.assertIsNone(approvals.is_approved("Refund", 200, "Rental Deposit", "RDEP-Y", agent))
		self.assertIsNone(approvals.is_approved("Refund", 120, "Rental Deposit", "RDEP-Y", other))

	def test_discount_over_limit_needs_cover(self):
		from types import SimpleNamespace

		frappe.db.set_single_value("Rental Settings", "discount_approval_limit", 20)
		self.addCleanup(frappe.db.set_single_value, "Rental Settings", "discount_approval_limit", 0)
		agent = staff_user("Rental Agent")
		frappe.set_user(agent)

		def booking(pct, new=False):
			line = SimpleNamespace(discount_pct=pct, discount_amount=pct)
			return SimpleNamespace(lines=[line], is_new=lambda: new, name="RB-DISC")

		approvals.enforce_discount(booking(20))  # at the limit
		for doc in (booking(25), booking(25, new=True)):
			with self.assertRaises(frappe.ValidationError):
				approvals.enforce_discount(doc)
		name = api.request_approval("Discount", 25, "Loyal client", "Rental Booking", "RB-DISC")["name"]
		frappe.set_user("Administrator")
		api.decide_approval(name, 1)
		frappe.set_user(agent)
		approvals.enforce_discount(booking(25))
		with self.assertRaises(frappe.ValidationError):  # approval covers 25, not 30
			approvals.enforce_discount(booking(30))
		frappe.set_user("Administrator")
		approvals.enforce_discount(booking(90, new=True))  # approvers are not held to the limit
