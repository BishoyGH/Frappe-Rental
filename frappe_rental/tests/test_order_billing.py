"""Rental Order billing (R043 to R045): schedule, Sales Invoice, payment, deposits, events and recurring runs."""

from datetime import date

import frappe
from frappe.utils import add_to_date, flt, getdate, now_datetime

from frappe_rental.services.billing import billable_events
from frappe_rental.services.core import deposits
from frappe_rental.services.orders import invoicing, lifecycle, usage
from frappe_rental.tests.order_fixtures import OrderCase

Y = 2031  # OrderCase makes sure the company has a fiscal year for it


class TestOneOffBilling(OrderCase):
	def test_hourly_booking_to_invoice_to_payment(self):
		rtype = self.make_type(time_unit="Hour")
		card = self.make_card([{"time_unit": "Hour", "rate": 50}])
		item, _ = self.make_item(rtype, card)
		start = add_to_date(now_datetime(), days=3)
		order = self.make_order(
			rtype,
			start,
			add_to_date(start, hours=4),
			[{"rental_item": item}],
			billing_timing="At confirmation",
		)
		order.confirm()
		order.reload()
		self.assertEqual(len(order.schedule), 1)
		row = order.schedule[0]
		self.assertEqual((row.status, flt(row.amount)), ("Invoiced", 200))
		si = frappe.get_doc("Sales Invoice", row.sales_invoice)
		self.assertEqual((si.docstatus, flt(si.grand_total), si.rental_order), (1, 200, order.name))
		self.assertEqual(flt(order.invoiced_amount), 200)
		self.pay(si.name)
		order.reload()
		self.assertEqual(order.schedule[0].status, "Paid")
		self.assertEqual(flt(order.paid_amount), 200)
		# a rerun bills nothing twice
		self.assertEqual(invoicing.invoice_due(order.name), None)
		self.assertEqual(frappe.db.count("Sales Invoice", {"rental_order": order.name, "docstatus": 1}), 1)

	def test_daily_in_advance_is_invoiced_on_its_date(self):
		rtype = self.make_type()
		item, _ = self.make_item(rtype, self.make_card())
		start = add_to_date(now_datetime(), days=5)
		order = self.make_order(rtype, start, add_to_date(start, days=3), [{"rental_item": item}])
		order.confirm()
		order.reload()
		self.assertEqual((order.schedule[0].status, flt(order.schedule[0].amount)), ("Planned", 300))
		self.assertEqual(invoicing.run_due(getdate()), [])
		made = invoicing.run_due(getdate(start))
		self.assertEqual(len(made), 1)
		self.assertEqual(invoicing.run_due(getdate(start)), [])  # idempotent

	def test_taxes_and_payment_terms_on_the_invoice(self):
		rtype = self.make_type()
		item, _ = self.make_item(rtype, self.make_card())
		terms = frappe.get_doc(
			{
				"doctype": "Payment Terms Template",
				"template_name": f"R4 Terms {frappe.generate_hash(length=5)}",
				"terms": [
					{
						"payment_term": self._term(),
						"description": "Half now",
						"invoice_portion": 50,
						"due_date_based_on": "Day(s) after invoice date",
						"credit_days": 0,
					},
					{
						"payment_term": self._term(),
						"description": "Half later",
						"invoice_portion": 50,
						"due_date_based_on": "Day(s) after invoice date",
						"credit_days": 30,
					},
				],
			}
		).insert()
		start = add_to_date(now_datetime(), days=1)
		order = self.make_order(
			rtype,
			start,
			add_to_date(start, days=2),
			[{"rental_item": item}],
			billing_timing="At confirmation",
			payment_terms_template=terms.name,
		)
		order.confirm()
		order.reload()
		si = frappe.get_doc("Sales Invoice", order.schedule[0].sales_invoice)
		self.assertEqual(len(si.payment_schedule), 2)
		self.assertEqual([flt(p.payment_amount) for p in si.payment_schedule], [100, 100])

	def _term(self):
		name = f"R4 term {frappe.generate_hash(length=5)}"
		frappe.get_doc(
			{
				"doctype": "Payment Term",
				"payment_term_name": name,
				"invoice_portion": 50,
				"due_date_based_on": "Day(s) after invoice date",
				"credit_days": 0,
			}
		).insert()
		return name


class TestDepositsAndEvents(OrderCase):
	def test_deposit_required_before_confirm_and_settled_later(self):
		rule = frappe.get_doc(
			{
				"doctype": "Rental Deposit Rule",
				"rule_name": f"R4 {frappe.generate_hash(length=5)}",
				"deposit_type": "Percent",
				"percent": 10,
				"refundable": 1,
			}
		).insert()
		rtype = self.make_type(requires_deposit=1, deposit_rule=rule.name)
		item, _ = self.make_item(rtype, self.make_card())
		start = add_to_date(now_datetime(), days=4)
		order = self.make_order(rtype, start, add_to_date(start, days=2), [{"rental_item": item}])
		self.assertEqual(flt(order.deposit_required), 20)
		deposit = frappe.db.get_value("Rental Deposit", {"rental_order": order.name})
		self.assertTrue(deposit)  # requested on save
		with self.assertRaises(frappe.ValidationError):
			order.confirm()
		self.assertTrue(deposits.collect(deposit, 20))
		order.reload()
		self.assertEqual(flt(order.deposit_paid), 20)
		order.confirm()
		order.reload()
		self.assertEqual(order.status, "Confirmed")
		self.assertTrue(deposits.refund(deposit))
		self.assertEqual(frappe.db.get_value("Rental Deposit", deposit, "status"), "Settled")

	def test_overage_waits_for_approval_then_joins_the_next_invoice(self):
		rtype = self.make_type(time_unit="Month")
		card = self.make_card(
			[{"time_unit": "Month", "rate": 100}],
			overage_tiers=[{"from_qty": 0, "rate": 0.5}, {"from_qty": 100, "rate": 0.25}],
		)
		item, _ = self.make_item(rtype, card)
		start = add_to_date(now_datetime(), days=1)
		order = self.make_order(
			rtype,
			start,
			add_to_date(start, months=2),
			[{"rental_item": item, "included_qty": 1000}],
			billing_frequency="Monthly",
		)
		order.confirm()
		order.reload()
		key = order.lines[0].row_key
		self.assertEqual(usage.overage_amount(order, order.lines[0], 900), 0)  # inside the allowance
		# 1150 used: 150 over the 1000 included = 100 x 0.5 + 50 x 0.25
		event = usage.charge_overage(order, key, 1150, "March")
		self.assertEqual(flt(frappe.db.get_value("Rental Billable Event", event, "amount")), 62.5)
		self.assertEqual(usage.charge_overage(order, key, 1150, "March"), event)  # once per period
		self.assertEqual(billable_events.pending(order.name), [])  # not approved, not billed
		usage.approve(event)
		self.assertEqual(billable_events.pending(order.name), [event])
		made = invoicing.run_due(getdate(start))
		si = frappe.get_doc("Sales Invoice", made[0])
		self.assertEqual(flt(si.grand_total), 100 + 62.5)
		self.assertEqual(frappe.db.get_value("Rental Billable Event", event, "status"), "Invoiced")


class TestRecurringBilling(OrderCase):
	def bill(self, order, day) -> int:
		"""Run the daily job for `day`; how many invoices it made for this order (other tests' orders may be due too)."""
		return len(
			[
				i
				for i in invoicing.run_due(day)
				if frappe.db.get_value("Sales Invoice", i, "rental_order") == order.name
			]
		)

	def monthly(self, end=True, **kw):
		rtype = self.make_type(time_unit="Month")
		card = self.make_card(
			[{"time_unit": "Month", "rate": 300}], rounding_mode=kw.pop("rounding_mode", "Pro-rata")
		)
		item, units = self.make_item(rtype, card)
		start = f"{Y}-01-01 09:00:00"
		order = self.make_order(
			rtype,
			start,
			f"{Y}-04-01 09:00:00" if end else None,
			[{"rental_item": item}],
			billing_frequency="Monthly",
			**kw,
		)
		return order, units

	def test_three_months_billed_one_by_one(self):
		order, _ = self.monthly()
		self.assertEqual(flt(order.grand_total), 900)
		order.confirm()
		order.reload()
		rows = order.schedule
		self.assertEqual(
			[(str(r.period_from), flt(r.amount)) for r in rows],
			[(f"{Y}-01-01", 300), (f"{Y}-02-01", 300), (f"{Y}-03-01", 300)],
		)
		self.assertEqual([str(r.invoice_date) for r in rows], [f"{Y}-01-01", f"{Y}-02-01", f"{Y}-03-01"])
		self.assertEqual(self.bill(order, date(Y, 1, 1)), 1)
		self.assertEqual(self.bill(order, date(Y, 1, 15)), 0)
		self.assertEqual(self.bill(order, date(Y, 3, 20)), 1)  # catches up: Feb and Mar on one invoice
		order.reload()
		self.assertEqual([r.status for r in order.schedule], ["Invoiced"] * 3)
		self.assertEqual(frappe.db.count("Sales Invoice", {"rental_order": order.name, "docstatus": 1}), 2)

	def test_arrears_bills_at_period_end(self):
		order, _ = self.monthly(billing_timing="In arrears")
		order.confirm()
		order.reload()
		self.assertEqual(
			[str(r.invoice_date) for r in order.schedule], [f"{Y}-01-31", f"{Y}-02-28", f"{Y}-03-31"]
		)

	def test_open_ended_keeps_extending(self):
		order, _ = self.monthly(end=False)
		order.confirm()
		order.reload()
		self.assertGreaterEqual(len(order.schedule), 2)  # this period and the next
		first = len(order.schedule)
		invoicing.run_due(date(Y, 1, 1))
		invoicing.run_due(date(Y, 4, 2))  # three months later
		order.reload()
		self.assertGreater(len(order.schedule), first)
		billed = [r for r in order.schedule if r.status in ("Invoiced", "Paid")]
		self.assertEqual(len(billed), 4)  # Jan, Feb, Mar, Apr: each once
		self.assertEqual(len({r.period_from for r in order.schedule}), len(order.schedule))
		self.assertTrue(all(flt(r.amount) == 300 for r in order.schedule))

	def test_price_is_frozen_at_confirmation(self):
		order, _ = self.monthly(end=False)
		order.confirm()
		card = frappe.get_doc(
			"Rental Rate Card", frappe.db.get_value("Rental Item", order.lines[0].rental_item, "rate_card")
		)
		card.rates[0].rate = 999
		card.save()
		frappe.get_doc("Rental Order", order.name).save()
		order.reload()
		self.assertTrue(all(flt(r.amount) == 300 for r in order.schedule))

	def test_a_partial_first_period_is_prorated(self):
		rtype = self.make_type(time_unit="Month")
		card = self.make_card([{"time_unit": "Month", "rate": 300}], rounding_mode="Pro-rata")
		item, _ = self.make_item(rtype, card)
		order = self.make_order(
			rtype,
			f"{Y}-01-01 09:00:00",
			f"{Y}-02-16 09:00:00",
			[{"rental_item": item}],
			billing_frequency="Monthly",
		)
		order.confirm()
		order.reload()
		self.assertEqual(len(order.schedule), 2)
		self.assertEqual(flt(order.schedule[0].amount), 300)
		self.assertAlmostEqual(flt(order.schedule[1].amount), 160.71, delta=0.01)  # 15 of 28 days


class TestCompletion(OrderCase):
	def test_ended_order_completes_once_everything_is_invoiced(self):
		rtype = self.make_type()
		item, _ = self.make_item(rtype, self.make_card())
		start = add_to_date(now_datetime(), days=-4)
		order = self.make_order(
			rtype,
			start,
			add_to_date(start, days=2),
			[{"rental_item": item}],
			billing_timing="At confirmation",
		)
		order.confirm()
		self.assertEqual(lifecycle.complete_ended(), [order.name])
		order.reload()
		self.assertEqual(order.status, "Completed")
