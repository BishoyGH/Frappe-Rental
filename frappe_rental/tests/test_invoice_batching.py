"""Invoice batching by customer schedule (F049): rows wait for the batch day, then go out together."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.billing import invoicing
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_invoicing as t23
from frappe_rental.tests.utils import make_customer

T23 = t23.TestInvoicing.__dict__


class TestInvoiceBatching(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	monthly_booking = T23["monthly_booking"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		self.customer = make_customer()

	def test_batch_days(self):
		self.assertTrue(invoicing.is_batch_day("Weekly", "2026-01-05"))  # Monday
		self.assertFalse(invoicing.is_batch_day("Weekly", "2026-01-06"))
		self.assertTrue(invoicing.is_batch_day("Monthly", "2026-02-01"))
		self.assertFalse(invoicing.is_batch_day("Monthly", "2026-02-02"))

	def test_monthly_batch_holds_then_sends_one_invoice(self):
		frappe.db.set_value("Customer", self.customer, "rental_invoice_batch", "Monthly")
		a = self.monthly_booking()
		b = self.monthly_booking()
		self.assertEqual(invoicing.batch_schedule(self.customer), "Monthly")
		self.assertTrue(
			all(r["held"] for r in invoicing.preview("2026-01-15") if r["customer"] == self.customer)
		)
		self.assertEqual(invoicing.run_due_invoices("2026-01-15"), [])  # held, not lost
		a.reload()
		self.assertEqual(a.billing_schedule[0].status, "Planned")
		made = invoicing.run_due_invoices("2026-02-01")
		self.assertEqual(len(made), 1)
		a.reload()
		b.reload()
		self.assertEqual(a.billing_schedule[0].sales_invoice, made[0])
		self.assertEqual(b.billing_schedule[0].sales_invoice, made[0])
		self.assertEqual(invoicing.run_due_invoices("2026-02-01"), [])  # idempotent

	def test_no_schedule_bills_on_the_due_run(self):
		a = self.monthly_booking()
		self.assertEqual(invoicing.batch_schedule(self.customer), "")
		self.assertTrue(invoicing.run_due_invoices("2026-01-15"))
		a.reload()
		self.assertEqual(a.billing_schedule[0].status, "Invoiced")
