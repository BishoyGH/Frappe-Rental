"""Deposit waiver fee (F067)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.services.core import deposit_waiver
from frappe_rental.tests import test_erpnext_sync as t16


class TestDepositWaiver(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		if not frappe.db.exists("Rental Deposit Rule", "F067 Rule"):
			frappe.get_doc(
				{
					"doctype": "Rental Deposit Rule",
					"rule_name": "F067 Rule",
					"deposit_type": "Fixed",
					"amount": 500,
					"waiver_percent": 10,
				}
			).insert()
		frappe.db.set_value("Rental Type", "T16 Device", "deposit_rule", "F067 Rule")

	@classmethod
	def tearDownClass(cls):
		frappe.db.set_value("Rental Type", "T16 Device", "deposit_rule", None)
		super().tearDownClass()

	def waived(self, flag=1):
		doc = self.booking(taxes=False, submit=False)
		doc.deposit_waived = flag
		doc.save()
		return doc

	def fee_rows(self, doc):
		return [c for c in doc.charges if c.description == "Deposit waiver"]

	def base(self, doc):
		"""Rent plus the other charges: what the fee is a percent of."""
		other = sum(flt(c.amount) for c in doc.charges if c.description != "Deposit waiver")
		return sum(flt(line.amount) for line in doc.lines) + other

	def test_normal_booking_keeps_its_deposit(self):
		doc = self.waived(0)
		self.assertEqual(doc.deposit_required, 500)
		self.assertFalse(self.fee_rows(doc))

	def test_waived_booking_pays_a_fee_and_no_deposit(self):
		plain = self.waived(0)
		doc = self.waived(1)
		rent = self.base(doc)
		self.assertEqual(doc.deposit_required, 0)
		self.assertEqual(len(self.fee_rows(doc)), 1)
		self.assertEqual(flt(self.fee_rows(doc)[0].amount, 2), flt(rent * 0.1, 2))
		self.assertEqual(flt(doc.net_total, 2), flt(plain.net_total + rent * 0.1, 2))

	def test_fee_is_recalculated_not_duplicated_on_save(self):
		doc = self.waived(1)
		doc.to_datetime = "2026-05-06 10:00"
		doc.save()
		doc.save()
		rent = self.base(doc)
		self.assertEqual(len(self.fee_rows(doc)), 1)
		self.assertEqual(flt(self.fee_rows(doc)[0].amount, 2), flt(rent * 0.1, 2))

	def test_unchecking_removes_the_fee_and_brings_back_the_deposit(self):
		doc = self.waived(1)
		doc.deposit_waived = 0
		doc.save()
		self.assertFalse(self.fee_rows(doc))
		self.assertEqual(doc.deposit_required, 500)

	def test_not_offered_without_a_waiver_percent(self):
		frappe.db.set_value("Rental Deposit Rule", "F067 Rule", "waiver_percent", 0)
		try:
			self.assertEqual(deposit_waiver.percent("T16 Device"), 0)
			copy = frappe.copy_doc(self.booking(taxes=False, submit=False))
			copy.deposit_waived = 1
			with self.assertRaises(frappe.ValidationError):
				copy.insert()
		finally:
			frappe.db.set_value("Rental Deposit Rule", "F067 Rule", "waiver_percent", 10)
