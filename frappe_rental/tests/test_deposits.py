"""Deposits (T25): GL entries asserted for collection and every settlement path."""

import frappe
from frappe.utils import flt

from frappe_rental.services.core import deposits
from frappe_rental.tests.order_fixtures import OrderCase


class TestDeposits(OrderCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		settings = frappe.get_single("Rental Settings")
		cls.liability = settings.deposit_liability_account
		cls.forfeit_income = settings.deposit_forfeiture_income_account
		cls.damage = settings.damage_recovery_account
		cls.cash = frappe.get_cached_value("Company", cls.company, "default_cash_account")
		cls.rule = frappe.get_doc(
			{
				"doctype": "Rental Deposit Rule",
				"rule_name": f"T25 Fixed {frappe.generate_hash(length=5)}",
				"deposit_type": "Fixed",
				"amount": 500,
				"refundable": 1,
			}
		).insert()

	def order(self):
		rtype = self.make_type(deposit_rule=self.rule.name)
		item, _ = self.make_item(rtype, self.make_card())
		start = frappe.utils.add_to_date(frappe.utils.now_datetime(), days=3)
		return self.make_order(
			rtype,
			start,
			frappe.utils.add_to_date(start, days=2),
			[{"rental_item": item}],
			billing_timing="At confirmation",
		)

	def deposit(self):
		doc = self.order()
		name = deposits.request(doc)
		self.assertTrue(name)
		return name

	def gl(self, je):
		rows = frappe.get_all(
			"GL Entry", filters={"voucher_no": je, "is_cancelled": 0}, fields=["account", "debit", "credit"]
		)
		return {(r.account, flt(r.debit, 2), flt(r.credit, 2)) for r in rows}

	def test_request_is_idempotent_and_emits(self):
		doc = self.order()
		a = deposits.request(doc)
		self.assertEqual(deposits.request(doc), a)
		self.assertEqual(frappe.db.get_value("Rental Deposit", a, "amount_required"), 500)
		self.assertTrue(
			frappe.db.exists("Rental Event Log", {"event": "deposit_requested", "reference_name": a})
		)

	def test_collect_posts_to_liability(self):
		name = self.deposit()
		je = deposits.collect(name, 500, cash_account=self.cash)
		self.assertEqual(self.gl(je), {(self.cash, 500, 0), (self.liability, 0, 500)})
		dep = frappe.get_doc("Rental Deposit", name)
		self.assertEqual(dep.status, "Held")
		self.assertEqual(flt(dep.balance_held), 500)
		self.assertEqual(flt(frappe.db.get_value("Rental Order", dep.rental_order, "deposit_paid")), 500)
		self.assertTrue(
			frappe.db.exists("Rental Event Log", {"event": "deposit_received", "reference_name": name})
		)

	def test_partial_collect(self):
		name = self.deposit()
		deposits.collect(name, 200, cash_account=self.cash)
		self.assertEqual(frappe.db.get_value("Rental Deposit", name, "status"), "Partly Received")

	def test_refund_path(self):
		name = self.deposit()
		deposits.collect(name, 500, cash_account=self.cash)
		je = deposits.refund(name, cash_account=self.cash)
		self.assertEqual(self.gl(je), {(self.liability, 500, 0), (self.cash, 0, 500)})
		self.assertEqual(frappe.db.get_value("Rental Deposit", name, "status"), "Settled")

	def test_apply_to_charges_then_refund_rest(self):
		name = self.deposit()
		deposits.collect(name, 500, cash_account=self.cash)
		je = deposits.apply(name, 120, income_account=self.damage)
		self.assertEqual(self.gl(je), {(self.liability, 120, 0), (self.damage, 0, 120)})
		rest = deposits.refund(name, cash_account=self.cash)
		self.assertEqual(self.gl(rest), {(self.liability, 380, 0), (self.cash, 0, 380)})
		dep = frappe.get_doc("Rental Deposit", name)
		self.assertEqual((dep.status, flt(dep.balance_held), len(dep.entries)), ("Settled", 0, 3))

	def test_apply_to_invoice_reduces_outstanding(self):
		name = self.deposit()
		deposits.collect(name, 500, cash_account=self.cash)
		order = frappe.get_doc("Rental Order", frappe.db.get_value("Rental Deposit", name, "rental_order"))
		order.confirm()
		order.reload()
		si = order.schedule[0].sales_invoice
		before = flt(frappe.db.get_value("Sales Invoice", si, "outstanding_amount"))
		deposits.apply(name, 100, sales_invoice=si)
		self.assertEqual(flt(frappe.db.get_value("Sales Invoice", si, "outstanding_amount")), before - 100)

	def test_forfeit_path(self):
		name = self.deposit()
		deposits.collect(name, 500, cash_account=self.cash)
		je = deposits.forfeit(name)
		self.assertEqual(self.gl(je), {(self.liability, 500, 0), (self.forfeit_income, 0, 500)})

	def test_cannot_settle_more_than_held(self):
		name = self.deposit()
		deposits.collect(name, 100, cash_account=self.cash)
		with self.assertRaises(frappe.ValidationError):
			deposits.refund(name, 150, cash_account=self.cash)
		with self.assertRaises(frappe.ValidationError):
			deposits.collect(name, 0, cash_account=self.cash)
