"""Lines supplied after signing (R046), renewal (R042) and cancellation of an order (R4)."""

from datetime import date

import frappe
from frappe.utils import add_to_date, flt, now_datetime

from frappe_rental.services.core import availability, cancellation
from frappe_rental.services.orders import invoicing, lines, renewal
from frappe_rental.tests.order_fixtures import OrderCase

Y = 2031


class TestRequestedLines(OrderCase):
	def copier_order(self):
		rtype = self.make_type(time_unit="Month", requires_contract=1)
		card = self.make_card(
			[{"time_unit": "Month", "rate": 500}],
			rounding_mode="Pro-rata",
			kind_prices=[
				{"kind": "Colour", "rate": 900, "overage_rate": 0.2},
				{"kind": "Black and white", "rate": 400, "overage_rate": 0.05},
			],
		)
		item, units = self.make_item(rtype, card, units=2)
		order = self.make_order(
			rtype,
			f"{Y}-03-01 09:00:00",
			f"{Y}-09-01 09:00:00",
			[
				{"kind": "Colour", "request_status": "Requested", "from_datetime": f"{Y}-03-01 09:00:00"},
				{"kind": "Black and white", "request_status": "Requested"},
			],
			billing_frequency="Monthly",
		)
		order.sign("Customer")
		order.reload()
		return order, item, units

	def test_signed_before_the_machines_exist(self):
		order, item, units = self.copier_order()
		colour, bw = order.lines
		self.assertEqual((flt(colour.rate), flt(bw.rate)), (900, 400))  # kind default copied onto the line
		self.assertEqual(flt(order.grand_total), 7800)  # six months of both machines
		order.confirm()
		order.reload()
		self.assertEqual(order.status, "Confirmed")
		self.assertEqual(order.schedule, [])  # nothing starts before handover
		self.assertEqual(frappe.db.count(availability.CACHE, {"source_name": order.name}), 0)
		self.assertEqual(invoicing.run_due(date(Y, 3, 5)), [])
		open_rows = [r for r in lines.unfilled() if r.parent == order.name]
		self.assertEqual(len(open_rows), 2)

		key = colour.row_key
		lines.set_sourcing(order, key)
		order.reload()
		self.assertEqual(order.lines[0].request_status, "Sourcing")
		order.assign_unit(key, units[0])
		order.reload()
		self.assertEqual((order.lines[0].request_status, order.lines[0].rental_unit), ("Assigned", units[0]))
		self.assertEqual(frappe.db.count(availability.CACHE, {"source_name": order.name}), 1)
		self.assertEqual(order.schedule, [])  # assigned is not handed over: still no rent
		self.assertEqual([r.row_key for r in lines.unfilled() if r.parent == order.name], [bw.row_key])

		handover = f"{Y}-03-11 10:00:00"
		lines.start(order, key, handover)
		order.reload()
		self.assertEqual(order.status, "Active")
		rows = order.schedule
		self.assertTrue(rows)
		self.assertEqual(str(rows[0].period_from), f"{Y}-03-11")  # rent starts at handover, not signing
		self.assertTrue(all(r.line == key for r in rows))
		self.assertEqual(flt(rows[0].amount), 900)
		self.assertEqual(len(rows), 6)

		# the black and white machine is still open; its rent has not started
		lines.cancel_request(order, bw.row_key)
		order.reload()
		self.assertEqual(len(order.lines), 1)

	def test_one_unit_cannot_be_given_twice(self):
		order, item, units = self.copier_order()
		order.confirm()
		order.reload()
		order.assign_unit(order.lines[0].row_key, units[0])
		order.reload()
		with self.assertRaises(availability.UnavailableError):
			order.assign_unit(order.lines[1].row_key, units[0])

	def test_the_unit_must_match_the_request(self):
		order, item, units = self.copier_order()
		other = self.make_type(time_unit="Month")
		_, other_units = self.make_item(other, self.make_card())
		with self.assertRaises(frappe.ValidationError):
			lines.assign(order, order.lines[0].row_key, other_units[0])

	def test_cancelling_before_assignment_is_free(self):
		order, item, units = self.copier_order()
		order.confirm()
		order.reload()
		self.assertTrue(cancellation.is_free(order))
		preview = order.cancellation_preview()
		self.assertEqual((preview["kept"], preview["fee"], preview["free"]), (0, 0, True))
		out = order.cancel_order()
		order.reload()
		self.assertEqual((order.status, out["fee_invoice"]), ("Cancelled", None))

	def test_assigned_lines_are_not_free(self):
		order, item, units = self.copier_order()
		order.confirm()
		order.reload()
		order.assign_unit(order.lines[0].row_key, units[0])
		order.reload()
		self.assertFalse(cancellation.is_free(order))
		with self.assertRaises(frappe.ValidationError):
			lines.cancel_request(order, order.lines[0].row_key)

	def test_a_line_can_be_requested_on_a_running_order(self):
		order, item, units = self.copier_order()
		order.confirm()
		order.reload()
		key = lines.add_request(order, model="Model Z", qty=1, rate=1200, start=f"{Y}-04-01 09:00:00")
		order.reload()
		added = order.lines[-1]
		self.assertEqual((added.row_key, added.request_status, flt(added.rate)), (key, "Requested", 1200))


class TestRenewal(OrderCase):
	def contract(self, **kw):
		rtype = self.make_type(time_unit="Month")
		card = self.make_card([{"time_unit": "Month", "rate": 300}], rounding_mode="Pro-rata")
		item, units = self.make_item(rtype, card)
		order = self.make_order(
			rtype,
			f"{Y}-01-01 09:00:00",
			f"{Y}-07-01 09:00:00",
			[{"rental_item": item, "included_qty": 500, "overage_rate": 0.1}],
			billing_frequency="Monthly",
			**kw,
		)
		order.confirm()
		order.reload()
		return order

	def test_renewal_starts_at_the_old_end_with_new_prices(self):
		order = self.contract(renewal_term_months=12)
		old_rate = flt(order.lines[0].rate)
		self.assertEqual(old_rate, 300)
		preview = renewal.preview(order, increase_percent=10)
		self.assertEqual((preview[0]["old_rate"], preview[0]["new_rate"]), (300, 330))
		name = order.renew(increase_percent=10)
		new = frappe.get_doc("Rental Order", name)
		self.assertEqual(new.status, "Confirmed")
		self.assertEqual(str(new.start_datetime), f"{Y}-07-01 09:00:00")
		self.assertEqual(str(new.end_datetime), f"{Y + 1}-07-01 09:00:00")
		self.assertEqual(flt(new.lines[0].rate), 330)
		self.assertEqual(new.lines[0].rental_item, order.lines[0].rental_item)
		self.assertEqual((flt(new.lines[0].included_qty), flt(new.lines[0].overage_rate)), (500, 0.1))
		self.assertEqual(new.renewed_from, order.name)
		self.assertEqual([flt(r.amount) for r in new.schedule][:2], [330, 330])
		order.reload()
		self.assertEqual(order.renewed_to, name)
		self.assertTrue(all(flt(r.amount) == 300 for r in order.schedule))  # the old prices end with the term
		with self.assertRaises(frappe.ValidationError):
			order.renew()  # once

	def test_per_line_prices_and_open_ended_orders(self):
		order = self.contract()
		key = order.lines[0].row_key
		new = frappe.get_doc("Rental Order", renewal.renew(order, term_months=3, prices={key: 350}))
		self.assertEqual(flt(new.lines[0].rate), 350)
		self.assertEqual(str(new.end_datetime), f"{Y}-10-01 09:00:00")
		rtype = self.make_type(time_unit="Month")
		item, _ = self.make_item(rtype, self.make_card([{"time_unit": "Month", "rate": 1}]))
		open_order = self.make_order(
			rtype, f"{Y}-01-01 09:00:00", None, [{"rental_item": item}], billing_frequency="Monthly"
		)
		open_order.confirm()
		with self.assertRaises(frappe.ValidationError):
			open_order.renew()

	def test_auto_renew_runs_inside_the_notice_window_once(self):
		order = self.contract(auto_renew=1, renewal_notice_days=30, renewal_increase_percent=5)
		self.assertEqual(renewal.run(date(Y, 5, 1)), [])  # too early
		made = renewal.run(date(Y, 6, 5))
		self.assertEqual(len(made), 1)
		self.assertEqual(flt(frappe.get_doc("Rental Order", made[0]).lines[0].rate), 315)
		self.assertEqual(renewal.run(date(Y, 6, 6)), [])  # not again
		self.assertEqual(frappe.db.get_value("Rental Order", order.name, "renewed_to"), made[0])


class TestCancelOrder(OrderCase):
	def paid_order(self, days_ahead):
		rule = self.make_policy()
		rtype = self.make_type(cancellation_policy=rule)
		item, _ = self.make_item(rtype, self.make_card())
		start = add_to_date(now_datetime(), days=days_ahead)
		order = self.make_order(
			rtype,
			start,
			add_to_date(start, days=2),
			[{"rental_item": item}],
			billing_timing="At confirmation",
		)
		order.confirm()
		order.reload()
		self.pay(order.schedule[0].sales_invoice)
		order.reload()
		return order

	def make_policy(self):
		name = f"R4 Policy {frappe.generate_hash(length=5)}"
		frappe.get_doc(
			{
				"doctype": "Rental Cancellation Policy",
				"policy_name": name,
				"tiers": [
					{"hours_before_start": 168, "refund_percent": 100, "fee": 0},
					{"hours_before_start": 0, "refund_percent": 50, "fee": 10},
				],
			}
		).insert()
		return name

	def test_early_cancel_refunds_everything(self):
		order = self.paid_order(20)
		self.assertEqual(flt(order.paid_amount), 200)
		out = order.cancel_order()
		self.assertEqual((flt(out["kept"]), flt(out["refund"])), (0, 200))
		order.reload()
		self.assertEqual(order.status, "Cancelled")
		self.assertEqual(len(out["credit_notes"]), 1)
		self.assertEqual(len(out["refund_entries"]), 1)
		self.assertEqual(frappe.db.count(availability.CACHE, {"source_name": order.name}), 0)

	def test_late_cancel_keeps_the_policy_share(self):
		order = self.paid_order(2)
		out = order.cancel_order()
		self.assertEqual((flt(out["kept"]), flt(out["refund"])), (110, 90))  # 50% of 200 plus a 10 fee
		order.reload()
		self.assertEqual(order.status, "Cancelled")
		self.assertTrue(all(r.status != "Planned" for r in order.schedule))

	def test_cancelling_twice_is_refused(self):
		order = self.paid_order(20)
		order.cancel_order()
		order.reload()
		with self.assertRaises(frappe.ValidationError):
			order.cancel_order()
