"""Billable events (R044): queued charges are invoiced once, on the right income account."""

import frappe
from frappe.utils import add_to_date, flt, getdate, now_datetime

from frappe_rental.services.billing import billable_events
from frappe_rental.services.orders import invoicing
from frappe_rental.tests.order_fixtures import OrderCase

Y = 2031


class TestBillableEvents(OrderCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		settings = frappe.get_single("Rental Settings")
		cls.late_account = settings.late_fee_income_account
		cls.damage_account = settings.damage_recovery_account

	def monthly(self):
		rtype = self.make_type(time_unit="Month")
		card = self.make_card([{"time_unit": "Month", "rate": 300}], rounding_mode="Pro-rata")
		item, _ = self.make_item(rtype, card)
		order = self.make_order(
			rtype,
			f"{Y}-01-01 09:00:00",
			f"{Y}-04-01 09:00:00",
			[{"rental_item": item}],
			billing_frequency="Monthly",
		)
		order.confirm()
		return order

	def items_for(self, si, rate):
		return [i for i in frappe.get_doc("Sales Invoice", si).items if flt(i.rate) == rate]

	def test_event_joins_next_period_invoice(self):
		order = self.monthly()
		ev = billable_events.add(order.name, "Late fee", 40, event_date=f"{Y}-01-20")
		invoicing.invoice_due(order.name, getdate(f"{Y}-01-10"))
		self.assertEqual(frappe.db.get_value("Rental Billable Event", ev, "status"), "Pending")
		invoicing.invoice_due(order.name, getdate(f"{Y}-02-02"))
		row = frappe.get_doc("Rental Billable Event", ev)
		self.assertEqual(row.status, "Invoiced")
		order.reload()
		self.assertEqual(row.sales_invoice, order.schedule[1].sales_invoice)
		item = self.items_for(row.sales_invoice, 40)[0]
		if self.late_account and frappe.db.get_value("Account", self.late_account, "company") == self.company:
			self.assertEqual(item.income_account, self.late_account)

	def test_event_billed_once_on_rerun(self):
		order = self.monthly()
		billable_events.add(order.name, "Delivery", 15, event_date=f"{Y}-01-01")
		invoicing.invoice_due(order.name, getdate(f"{Y}-01-02"))
		invoicing.invoice_due(order.name, getdate(f"{Y}-01-02"))
		invoices = frappe.get_all("Sales Invoice", {"rental_order": order.name}, pluck="name")
		billed = frappe.get_all("Sales Invoice Item", filters={"rate": 15, "parent": ["in", invoices]})
		self.assertEqual(len(billed), 1)

	def test_leftover_events_get_own_invoice(self):
		rtype = self.make_type()
		item, _ = self.make_item(rtype, self.make_card())
		start = add_to_date(now_datetime(), days=2)
		order = self.make_order(
			rtype,
			start,
			add_to_date(start, days=1),
			[{"rental_item": item}],
			billing_timing="At confirmation",
		)
		order.confirm()  # the one row is invoiced; no planned row is left
		ev = billable_events.add(order.name, "Damage", 70, event_date=getdate())
		si = invoicing.invoice_due(order.name, getdate())
		row = frappe.get_doc("Rental Billable Event", ev)
		self.assertEqual((row.status, row.sales_invoice), ("Invoiced", si))
		order.reload()
		self.assertNotEqual(row.sales_invoice, order.schedule[0].sales_invoice)
		item = self.items_for(row.sales_invoice, 70)[0]
		if (
			self.damage_account
			and frappe.db.get_value("Account", self.damage_account, "company") == self.company
		):
			self.assertEqual(item.income_account, self.damage_account)
		self.assertIsNone(invoicing.invoice_due(order.name, getdate()))

	def test_add_is_idempotent_per_source(self):
		order = self.monthly()
		a = billable_events.add(order.name, "Late fee", 10, source=order)
		b = billable_events.add(order.name, "Late fee", 10, source=order)
		self.assertEqual(a, b)

	def test_amount_must_be_positive(self):
		order = self.monthly()
		with self.assertRaises(frappe.ValidationError):
			billable_events.add(order.name, "Other", 0)
