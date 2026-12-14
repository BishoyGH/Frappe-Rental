"""The six acceptance scenarios of the manual (R8), end to end on the real engine, plus the sample data seed."""

import frappe
from frappe.utils import flt

from frappe_rental.services.billing import billable_events
from frappe_rental.services.orders import meters, visits
from frappe_rental.services.setup import sample_data
from frappe_rental.tests.test_handover import HandoverCase, Y


class TestScenarios(HandoverCase):
	def test_hall_by_the_hour(self):
		rtype = self.make_type(time_unit="Hour")
		item, units = self.make_item(rtype, self.make_card([{"time_unit": "Hour", "rate": 400}]))
		order = self.make_order(
			rtype,
			f"{Y}-06-01 18:00:00",
			f"{Y}-06-01 22:00:00",
			[{"rental_item": item}],
			billing_timing="At confirmation",
		)
		order.confirm()
		order.reload()
		self.assertEqual(flt(order.grand_total), 1600)
		self.assertEqual(order.schedule[0].status, "Invoiced")

	def test_car_by_the_day_with_meter_overage(self):
		rtype = self.make_type(meter_unit="Km")
		card = self.make_card([{"time_unit": "Day", "rate": 900}], overage_tiers=[{"from_qty": 0, "rate": 3}])
		item, units = self.make_item(rtype, card)
		order = self.make_order(
			rtype,
			f"{Y}-06-01 09:00:00",
			f"{Y}-06-04 09:00:00",
			[{"rental_item": item, "rental_unit": units[0], "included_qty": 300}],
		)
		order.confirm()
		order.reload()
		self.assertEqual(flt(order.net_total), 2700)
		self.hand(order, [{"rental_unit": units[0], "meter_reading": 10000}])
		self.hand(order, [{"rental_unit": units[0], "meter_reading": 10400}], "Return")
		order.reload()
		# the return handover read the odometer and queued the extra use
		events = frappe.get_all(
			"Rental Billable Event",
			{"rental_order": order.name, "event_type": "Overage"},
			["amount", "approved"],
		)
		self.assertEqual([(flt(e.amount), e.approved) for e in events], [(300, 0)])  # 100 km x 3, waits

	def test_tool_by_the_week(self):
		rtype = self.make_type(time_unit="Week")
		item, units = self.make_item(rtype, self.make_card([{"time_unit": "Week", "rate": 250}]), units=4)
		order = self.make_order(
			rtype,
			f"{Y}-06-01 09:00:00",
			f"{Y}-06-15 09:00:00",
			[{"rental_item": item, "rental_unit": units[0]}],
		)
		order.confirm()
		order.reload()
		self.assertEqual(flt(order.net_total), 500)  # two weeks

	def test_copiers_monthly_one_counter_per_machine(self):
		rtype = self.make_type(time_unit="Month", requires_contract=1, meter_unit="Pages")
		card = self.make_card(
			[{"time_unit": "Month", "rate": 600}],
			kind_prices=[{"kind": "Colour", "rate": 1200, "overage_rate": 0.6}],
		)
		item, units = self.make_item(rtype, card, units=2)
		order = self.make_order(
			rtype,
			f"{Y}-03-01 09:00:00",
			f"{Y}-09-01 09:00:00",
			[
				{"rental_item": item, "rental_unit": u, "included_qty": 1000, "overage_rate": 0.6}
				for u in units
			],
			billing_frequency="Monthly",
		)
		order.sign("Customer")
		order.reload()
		order.confirm()
		order.reload()
		for u in units:
			meters.start_billing(u, 0)
		self.assertEqual(frappe.db.count("Rental Meter", {"rental_unit": ["in", units]}), 2)
		events = [
			meters.close_period(order, row.row_key, 1500 + i * 500, "March")
			for i, row in enumerate(order.lines)
		]
		self.assertEqual(
			[flt(frappe.db.get_value("Rental Billable Event", e, "amount")) for e in events], [300, 600]
		)

	def test_guard_post_billed_from_timesheets(self):
		rtype = self.make_type(time_unit="Hour")
		order, item, units = self.confirmed(rtype, self.make_card([{"time_unit": "Hour", "rate": 80}]))
		task = visits.create(order.name, "Shift", f"{Y}-05-02 20:00:00", unit=units[0], subject="Night 1")
		visits.log_time(task, 10, employee=self.employee(), from_time=f"{Y}-05-02 20:00:00")
		made = visits.bill_timesheets(order.name)
		self.assertEqual(
			[flt(frappe.db.get_value("Rental Billable Event", e, "amount")) for e in made], [800]
		)
		self.assertEqual(visits.bill_timesheets(order.name), made)  # once per timesheet
		self.assertEqual(billable_events.pending(order.name), made)  # joins the next invoice

	def test_cleaning_site_rounds(self):
		rtype = self.make_type(mode="Service", time_unit="Day", visit_every_days=1)
		order, item, units = self.confirmed(rtype, self.make_card([{"time_unit": "Day", "rate": 500}]))
		task = visits.create(order.name, "Cleaning", f"{Y}-05-02 07:00:00", unit=units[0], subject="Round")
		visits.log_time(task, 3, employee=self.employee(), from_time=f"{Y}-05-02 07:00:00")
		visits.complete(task)
		self.assertEqual(frappe.db.get_value("Task", task, "status"), "Completed")
		self.assertEqual(visits.hours_for(order.name), 3)


class TestSampleData(HandoverCase):
	def test_seed_is_idempotent_and_books(self):
		first = sample_data.seed_demo()
		counts = {
			d: frappe.db.count(d) for d in ("Rental Type", "Rental Item", "Rental Unit", "Rental Order")
		}
		second = sample_data.seed_demo()
		self.assertEqual(counts, {d: frappe.db.count(d) for d in counts})
		self.assertEqual(len(first["items"]), 6)
		self.assertEqual(second["customer"], "Sample Customer")
		self.assertTrue(frappe.db.exists("Rental Order", {"rental_type": "Hall"}))
