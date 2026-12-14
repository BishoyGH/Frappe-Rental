"""Rental Order (R040, R041): quoting, state machine, hold, confirm and the availability it takes."""

import frappe
from frappe.utils import add_to_date, flt, now_datetime

from frappe_rental.services.core import availability
from frappe_rental.tests.order_fixtures import OrderCase


class TestOrderQuote(OrderCase):
	def test_hourly_quote(self):
		rtype = self.make_type(time_unit="Hour")
		card = self.make_card([{"time_unit": "Hour", "rate": 50}])
		item, units = self.make_item(rtype, card)
		order = self.make_order(
			rtype, "2031-03-02 10:00", "2031-03-02 12:30", [{"rental_item": item, "rental_unit": units[0]}]
		)
		line = order.lines[0]
		self.assertEqual((line.time_unit, flt(line.units), flt(line.rate)), ("Hour", 3, 50))
		self.assertEqual(flt(order.grand_total), 150)
		self.assertEqual(order.status, "Draft")

	def test_daily_and_agreed_price(self):
		rtype = self.make_type()
		card = self.make_card([{"time_unit": "Day", "rate": 100}])
		item, _ = self.make_item(rtype, card)
		order = self.make_order(
			rtype,
			"2031-03-02 10:00",
			"2031-03-05 10:00",
			[{"rental_item": item, "rate": 80, "price_agreed": 1}],
		)
		self.assertEqual(flt(order.lines[0].amount), 240)  # the customer's own price, three days
		order.lines[0].price_agreed = 0
		order.save()
		self.assertEqual(flt(order.lines[0].amount), 300)  # the card again

	def test_kind_price_copied_onto_the_line(self):
		rtype = self.make_type(time_unit="Month")
		card = self.make_card(
			[{"time_unit": "Month", "rate": 500}],
			kind_prices=[{"kind": "Colour", "rate": 900, "overage_rate": 0.2}],
		)
		item, _ = self.make_item(rtype, card)
		order = self.make_order(
			rtype, "2031-03-01 09:00", "2031-04-01 09:00", [{"rental_item": item, "kind": "colour"}]
		)
		line = order.lines[0]
		self.assertEqual((flt(line.rate), line.price_agreed, flt(line.overage_rate)), (900, 1, 0.2))
		self.assertEqual(flt(line.amount), 900)
		line.rate = 850  # editable per customer
		order.save()
		self.assertEqual(flt(order.lines[0].amount), 850)

	def test_open_ended_is_quoted_for_one_period(self):
		rtype = self.make_type(time_unit="Month")
		card = self.make_card([{"time_unit": "Month", "rate": 300}])
		item, _ = self.make_item(rtype, card)
		order = self.make_order(
			rtype, "2031-03-01 00:00", None, [{"rental_item": item}], billing_frequency="Monthly"
		)
		self.assertEqual(flt(order.grand_total), 300)
		self.assertIsNone(order.end_datetime)
		with self.assertRaises(frappe.ValidationError):  # open-ended needs a frequency
			self.make_order(rtype, "2031-03-01 00:00", None, [{"rental_item": item}])

	def test_line_rules(self):
		rtype = self.make_type()
		other = self.make_type()
		card = self.make_card()
		item, _ = self.make_item(rtype, card)
		other_item, _ = self.make_item(other, card)
		with self.assertRaises(frappe.ValidationError):  # item of another type
			self.make_order(rtype, "2031-03-02 10:00", "2031-03-03 10:00", [{"rental_item": other_item}])
		with self.assertRaises(frappe.ValidationError):  # end before start
			self.make_order(rtype, "2031-03-03 10:00", "2031-03-02 10:00", [{"rental_item": item}])
		with self.assertRaises(frappe.ValidationError):  # quantity above 1 on an exclusive type
			self.make_order(rtype, "2031-03-02 10:00", "2031-03-03 10:00", [{"rental_item": item, "qty": 2}])


class TestOrderLifecycle(OrderCase):
	def order(self, **kw):
		rtype = self.make_type(**{k: v for k, v in kw.items() if k in ("requires_hold",)})
		card = self.make_card()
		item, units = self.make_item(rtype, card)
		start = add_to_date(now_datetime(), days=10)
		order = self.make_order(
			rtype,
			start,
			add_to_date(start, days=2),
			[{"rental_item": item}],
			billing_timing="At confirmation",
		)
		return order, item, units

	def test_hold_confirm_reserves_and_releases(self):
		order, item, units = self.order()
		order.hold()
		order.reload()
		self.assertEqual(order.status, "Hold")
		self.assertTrue(order.hold_expires_on)
		self.assertEqual(frappe.db.count(availability.CACHE, {"source_name": order.name}), 1)
		order.confirm()
		order.reload()
		self.assertEqual(order.status, "Confirmed")
		self.assertIsNone(order.hold_expires_on)
		self.assertEqual(order.lines[0].rental_unit, units[0])
		# the unit is taken: a second order for the same dates cannot be confirmed
		rival = self.make_order(
			order.rental_type, order.start_datetime, order.end_datetime, [{"rental_item": item}]
		)
		with self.assertRaises(availability.UnavailableError):
			rival.confirm()

	def test_state_machine(self):
		order, _, _ = self.order()
		with self.assertRaises(frappe.ValidationError):
			order.complete()  # a draft cannot complete
		order.status = "Confirmed"  # no editing the status by hand
		with self.assertRaises(frappe.ValidationError):
			order.save()
		order.reload()
		order.confirm()
		order.reload()
		with self.assertRaises(frappe.ValidationError):
			order.hold()
		order.cancel_order()
		order.reload()
		self.assertEqual(order.status, "Cancelled")
		self.assertEqual(frappe.db.count(availability.CACHE, {"source_name": order.name}), 0)
		with self.assertRaises(frappe.ValidationError):
			order.confirm()

	def test_hold_expires(self):
		from frappe_rental.services.orders import lifecycle

		order, _, _ = self.order()
		order.hold()
		self.assertEqual(lifecycle.expire_holds(add_to_date(now_datetime(), hours=2)), [order.name])
		order.reload()
		self.assertEqual(order.status, "Draft")
		self.assertEqual(frappe.db.count(availability.CACHE, {"source_name": order.name}), 0)
		self.assertEqual(lifecycle.expire_holds(add_to_date(now_datetime(), hours=2)), [])  # twice is safe

	def test_type_can_require_a_hold(self):
		order, _, _ = self.order(requires_hold=1)
		with self.assertRaises(frappe.ValidationError):
			order.confirm()
		order.hold()
		order.confirm()
		order.reload()
		self.assertEqual(order.status, "Confirmed")

	def test_signed_terms_when_the_type_needs_a_contract(self):
		rtype = self.make_type(requires_contract=1)
		item, _ = self.make_item(rtype, self.make_card())
		start = add_to_date(now_datetime(), days=10)
		order = self.make_order(rtype, start, add_to_date(start, days=1), [{"rental_item": item}])
		with self.assertRaises(frappe.ValidationError):
			order.confirm()
		from frappe_rental import api

		self.assertTrue(api.order(order.name)["requires_contract"])  # the screen offers Sign, then Confirm
		order.sign("Customer Signer")
		order.reload()
		self.assertEqual((order.is_signed, order.signed_by), (1, "Customer Signer"))
		order.confirm()
		order.reload()
		self.assertEqual(order.status, "Confirmed")
