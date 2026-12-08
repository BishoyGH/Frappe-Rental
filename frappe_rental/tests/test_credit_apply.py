"""Credit auto-applied to new rental invoices (F043 follow-up)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.services.billing import invoicing
from frappe_rental.services.core import credit
from frappe_rental.tests import test_invoicing as t23
from frappe_rental.tests.utils import make_customer


class TestCreditApply(FrappeTestCase):
	_tax_template = t23.TestInvoicing.__dict__["_tax_template"]
	make_fixtures = t23.TestInvoicing.__dict__["make_fixtures"]
	booking = t23.TestInvoicing.__dict__["booking"]
	monthly_booking = t23.TestInvoicing.__dict__["monthly_booking"]
	invoices = t23.TestInvoicing.__dict__["invoices"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		self.customer = make_customer()  # a fresh ledger per test
		frappe.db.set_single_value("Rental Settings", "auto_apply_credit", 1)

	def tearDown(self):
		frappe.db.set_single_value("Rental Settings", "auto_apply_credit", 0)

	def test_credit_is_taken_off_the_invoice_once(self):
		credit.add(self.customer, 50)
		doc = self.monthly_booking("2026-05-01 00:00", "2026-06-01 00:00")
		before = credit.balance(self.customer)
		invoicing.run_due_invoices("2026-05-02")
		invoicing.run_due_invoices("2026-05-02")
		si = frappe.get_doc("Sales Invoice", self.invoices(doc)[0])
		self.assertEqual(flt(si.discount_amount), 50)
		self.assertEqual(flt(si.net_total), flt(si.total) - 50)
		self.assertEqual(credit.balance(self.customer), before - 50)
		self.assertEqual(
			len(frappe.get_all(credit.DOCTYPE, {"kind": "Applied", "reference_name": si.name})), 1
		)

	def test_off_by_default_and_never_above_total(self):
		frappe.db.set_single_value("Rental Settings", "auto_apply_credit", 0)
		credit.add(self.customer, 10)
		doc = self.monthly_booking("2026-07-01 00:00", "2026-08-01 00:00")
		invoicing.run_due_invoices("2026-07-02")
		si = frappe.get_doc("Sales Invoice", self.invoices(doc)[0])
		self.assertEqual(flt(si.discount_amount), 0)
		frappe.db.set_single_value("Rental Settings", "auto_apply_credit", 1)
		credit.add(self.customer, 1_000_000)
		doc2 = self.monthly_booking("2026-09-01 00:00", "2026-10-01 00:00")
		invoicing.run_due_invoices("2026-09-02")
		si2 = frappe.get_doc("Sales Invoice", self.invoices(doc2)[0])
		self.assertEqual(flt(si2.grand_total), 0)

	def test_cancelling_the_invoice_gives_credit_back(self):
		credit.add(self.customer, 30)
		doc = self.monthly_booking("2026-11-01 00:00", "2026-12-01 00:00")
		invoicing.run_due_invoices("2026-11-02")
		si = frappe.get_doc("Sales Invoice", self.invoices(doc)[0])
		used = credit.balance(self.customer)
		# Rental invoices are normally reversed with a credit note, which the booking's schedule links to;
		# the hook itself is what a cancel runs, so call it directly (twice: it must not pay back twice).
		credit.invoice_on_cancel(si)
		credit.invoice_on_cancel(si)
		self.assertEqual(credit.balance(self.customer), used + 30)
