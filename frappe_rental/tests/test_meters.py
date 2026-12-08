"""Meters (F269 to F274): per-unit meters, rollover, swap and reset, review, contract periods, tiers, reminders."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.api import metering as api
from frappe_rental.services.machines import meter_periods, metering
from frappe_rental.tests import test_metering as t49
from frappe_rental.tests.test_contracts import make_contract
from frappe_rental.tests.test_staff_alerts import staff_user, unread


class TestMeters(FrappeTestCase):
	_tax_template = t49.TestMetering.__dict__["_tax_template"]
	make_fixtures = t49.TestMetering.__dict__["make_fixtures"]
	book = t49.TestMetering.__dict__["book"]
	handover = t49.TestMetering.__dict__["handover"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		if not frappe.db.exists("Rental Type", t49.TYPE):
			frappe.get_doc(
				{
					"doctype": "Rental Type",
					"type_name": t49.TYPE,
					"mode": "Resource",
					"time_unit": "Day",
					"requires_hold": 0,
					"identification_mode": "None",
					"meter_unit": "Km",
					"included_allowance": 100,
					"overage_rate": 2,
				}
			).insert()

	def setUp(self):
		frappe.set_user("Administrator")

	def meter(self, unit, **kw):
		return metering.create_meter(unit, **{"kind": "Distance", "meter_unit": "Km", **kw})

	def contract(self, **kw):
		from frappe_rental.services.contracts import contracts

		doc = make_contract(
			customer=self.customer, included_allowance=100, allowance_unit="Km", overage_rate=2, **kw
		)
		contracts.send_for_signature(doc)
		contracts.activate(doc, "Jane")
		return doc

	def read(self, booking, unit, value, when, **kw):
		return metering.record(booking.name, unit, value, "API", when, **kw)

	def status(self, name):
		return frappe.db.get_value(
			"Rental Meter Reading", name, ["review_status", "rolled_over"], as_dict=True
		)

	def test_reading_links_to_the_units_meter_and_one_active_per_kind(self):
		booking, unit = self.book()
		m = self.meter(unit)
		with self.assertRaises(frappe.ValidationError):
			self.meter(unit)
		self.handover(booking, "Check-out", "2026-07-01 10:00", unit, 1000)
		self.assertEqual(
			frappe.db.get_value("Rental Meter Reading", {"rental_handover": ["is", "set"]}, "meter"), m
		)
		name = self.read(booking, unit, 1040, "2026-07-02 10:00")
		self.assertEqual(
			frappe.db.get_value("Rental Meter Reading", name, ["meter", "meter_unit"], as_dict=True),
			{"meter": m, "meter_unit": "Km"},
		)
		self.assertEqual(metering.usage(booking.name)["total"], 40)
		self.assertEqual([r["reading"] for r in api.history(m)][0], 1040)

	def test_rollover_counts_the_distance_round_the_dial(self):
		booking, unit = self.book()
		self.meter(unit, rollover_limit=10000)
		self.read(booking, unit, 9950, "2026-07-01 10:00")
		name = self.read(booking, unit, 50, "2026-07-02 10:00")
		self.assertEqual(self.status(name), {"review_status": None, "rolled_over": 1})
		self.assertEqual(metering.usage(booking.name)["total"], 100)

	def test_odd_readings_wait_for_a_manager(self):
		booking, unit = self.book()
		self.meter(unit, max_jump=500)
		self.read(booking, unit, 1000, "2026-07-01 10:00")
		low = self.read(booking, unit, 900, "2026-07-01 11:00")
		jump = self.read(booking, unit, 2000, "2026-07-01 12:00")
		self.assertEqual(self.status(low)["review_status"], "Pending")
		self.assertEqual(self.status(jump)["review_status"], "Pending")
		self.assertEqual(metering.usage(booking.name)["total"], 0)
		self.assertEqual(len(metering.review_queue()), 2)
		agent = staff_user("Rental Agent")
		frappe.set_user(agent)
		with self.assertRaises(frappe.PermissionError):
			metering.review(jump, True)
		frappe.set_user("Administrator")
		self.assertEqual(metering.review(jump, True), "Approved")
		self.assertEqual(metering.review(low, False), "Rejected")
		self.assertEqual(metering.usage(booking.name)["total"], 1000)
		with self.assertRaises(frappe.ValidationError):
			metering.review(jump, True)  # decided already

	def test_swap_keeps_history_and_continues_on_the_new_meter(self):
		booking, unit = self.book()
		old = self.meter(unit)
		self.read(booking, unit, 500, "2026-07-01 10:00")
		new = metering.swap(old, new_start_value=0, final_reading=560, booking=booking.name)
		self.assertEqual(
			frappe.db.get_value("Rental Meter", old, ["status", "replaced_by"], as_dict=True),
			{"status": "Replaced", "replaced_by": new},
		)
		self.read(booking, unit, 0, "2026-07-02 10:00")
		self.read(booking, unit, 30, "2026-07-02 18:00")
		self.assertEqual(metering.usage(booking.name)["total"], 90)  # 60 on the old, 30 on the new
		self.assertEqual(frappe.db.get_value("Rental Meter Reading", {"meter": new}, "meter"), new)
		with self.assertRaises(frappe.ValidationError):
			metering.swap(old)

	def test_reset_adds_no_use(self):
		booking, unit = self.book()
		m = self.meter(unit)
		self.read(booking, unit, 100, "2026-07-01 10:00")
		metering.reset(m, booking.name, 150, 0, "2026-07-02 10:00")
		self.read(booking, unit, 20, "2026-07-03 09:00")
		self.assertEqual(metering.usage(booking.name)["total"], 70)

	def test_estimate_is_replaced_by_the_true_reading(self):
		booking, unit = self.book()
		m = self.meter(unit)
		self.read(booking, unit, 0, "2026-07-01 00:00")
		self.read(booking, unit, 100, "2026-07-02 00:00")
		est = metering.estimate(m, booking.name, "2026-07-03 00:00")
		self.assertEqual(
			frappe.db.get_value("Rental Meter Reading", est, ["reading", "estimated"], as_dict=True),
			{"reading": 200, "estimated": 1},
		)
		self.assertEqual(metering.usage(booking.name)["total"], 200)
		self.read(
			booking, unit, 150, "2026-07-03 12:00"
		)  # true, lower than the estimate: true-up, not a review
		self.assertEqual(metering.usage(booking.name)["total"], 150)

	def test_contract_period_tiers_minimum_and_idempotent_billing(self):
		c = self.contract(allowance_period="Monthly", minimum_charge=0)
		c.set("overage_tiers", [{"from_qty": 0, "rate": 2}, {"from_qty": 50, "rate": 3}])
		c.save()
		booking, unit = self.book(rental_contract=c.name)
		self.meter(unit)
		self.read(booking, unit, 1000, "2026-07-01 00:00")
		self.read(booking, unit, 1160, "2026-07-31 12:00")
		r = meter_periods.report(c.name, "2026-07-15")
		self.assertEqual(
			(str(r["start"]), str(r["end"]), r["used"], r["allowance"], r["extra"]),
			("2026-07-01", "2026-07-31", 160, 100, 60),
		)
		self.assertEqual(r["amount"], 130)  # 50 x 2 + 10 x 3
		self.assertEqual(metering.settle(booking.name), None)  # the contract counts it, not the booking
		first = meter_periods.bill_period(c.name, "2026-07-15")
		self.assertEqual(meter_periods.bill_period(c.name, "2026-07-20"), first)
		events = frappe.get_all(
			"Rental Billable Event", filters={"rental_contract": c.name}, fields=["amount", "description"]
		)
		self.assertEqual([flt(e.amount) for e in events], [130])
		self.assertIn("1000.0 to 1160.0", events[0].description)
		self.read(booking, unit, 1170, "2026-07-31 20:00")  # a late reading true-up
		meter_periods.bill_period(c.name, "2026-07-15")
		self.assertEqual(flt(frappe.db.get_value("Rental Billable Event", first, "amount")), 160)

	def test_minimum_charge_and_flat_rate(self):
		c = self.contract(allowance_period="Monthly", minimum_charge=50)
		booking, unit = self.book(rental_contract=c.name)
		self.read(booking, unit, 0, "2026-07-01 00:00")
		self.read(booking, unit, 110, "2026-07-30 00:00")
		self.assertEqual(meter_periods.report(c.name, "2026-07-10")["amount"], 50)  # 10 x 2 = 20, minimum 50
		self.assertEqual(meter_periods.report(c.name, "2026-06-10")["amount"], 0)

	def test_unused_allowance_carries_forward_and_expires(self):
		c = self.contract(
			allowance_period="Monthly", carry_over=1, carry_expiry_periods=1, start_date="2026-06-01"
		)
		booking, unit = self.book(rental_contract=c.name)
		self.read(booking, unit, 0, "2026-06-01 00:00")
		self.read(booking, unit, 40, "2026-06-30 00:00")
		self.read(booking, unit, 180, "2026-07-30 00:00")
		july = meter_periods.report(c.name, "2026-07-10")
		self.assertEqual((july["used"], july["allowance"], july["extra"]), (140, 160, 0))
		self.read(booking, unit, 300, "2026-08-30 00:00")
		aug = meter_periods.report(c.name, "2026-08-10")  # June's carry is gone, July left 20 over
		self.assertEqual((aug["used"], aug["allowance"], aug["extra"]), (120, 120, 0))
		c.db_set("carry_over", 0)
		self.assertEqual(meter_periods.report(c.name, "2026-07-10")["extra"], 40)

	def test_per_unit_allowance(self):
		c = self.contract(allowance_period="Monthly", allowance_scope="Per unit")
		a, ua = self.book(rental_contract=c.name)
		b, ub = self.book(rental_contract=c.name)
		self.read(a, ua, 0, "2026-07-01 00:00")
		self.read(a, ua, 150, "2026-07-30 00:00")
		self.read(b, ub, 0, "2026-07-01 00:00")
		self.read(b, ub, 20, "2026-07-30 00:00")
		r = meter_periods.report(c.name, "2026-07-10")
		self.assertEqual(
			(r["used"], r["allowance"], r["extra"]), (170, 200, 50)
		)  # the quiet unit does not cover the busy one

	def test_daily_run_bills_and_warns_once(self):
		c = self.contract(allowance_period="Monthly")
		booking, unit = self.book(rental_contract=c.name)
		self.read(booking, unit, 0, "2026-07-01 00:00")
		self.read(booking, unit, 130, "2026-07-20 00:00")
		manager = staff_user("Rental Manager")
		frappe.db.delete("Rental Alert Rule")
		meter_periods.run("2026-07-21")
		self.assertTrue(unread(manager, c.name))  # near limit, 130 of 100
		self.assertEqual(meter_periods.run("2026-07-22")["warned"], 0)
		meter_periods.run("2026-08-02")
		meter_periods.run("2026-08-03")  # same period, same charge, still one
		self.assertEqual(
			frappe.db.count("Rental Billable Event", {"rental_contract": c.name, "event_type": "Overage"}), 1
		)

	def test_missed_reading_reminder_fires_once(self):
		c = self.contract(allowance_period="Monthly", reading_frequency="Weekly")
		booking, unit = self.book(rental_contract=c.name)
		m = self.meter(unit)
		self.read(booking, unit, 10, "2026-07-01 10:00")
		self.assertEqual(meter_periods.missed_readings("2026-07-05"), [])
		rows = meter_periods.missed_readings("2026-07-12")
		self.assertEqual(
			[(r["contract"], r["meter"]) for r in rows if r["contract"] == c.name], [(c.name, m)]
		)
		self.assertEqual(meter_periods.remind("2026-07-12") >= 1, True)
		self.assertEqual(meter_periods.remind("2026-07-13"), 0)

	def test_portal_reading_needs_the_customers_own_contract(self):
		c = self.contract(allowance_period="Monthly")
		booking, unit = self.book(rental_contract=c.name)
		m = self.meter(unit)
		stranger = staff_user("Rental Agent")
		frappe.set_user(stranger)
		with self.assertRaises(frappe.DoesNotExistError):
			api.my_add_reading(c.name, m, 5)
		frappe.set_user("Administrator")
		view = meter_periods.portal_view(c.name)
		self.assertEqual([x["name"] for x in view["meters"]], [m])
		self.assertEqual(view["usage"]["allowance"], 100)

	def test_portal_reading_keeps_a_private_photo_and_refuses_other_files(self):
		import base64

		c = self.contract(allowance_period="Monthly")
		booking, unit = self.book(rental_contract=c.name)
		m = self.meter(unit)
		png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 40).decode()
		with self.assertRaises(frappe.ValidationError):
			metering.record_for_customer(
				booking.name, unit, 5, m, "a.pdf", "data:application/pdf;base64,AAAA"
			)
		name = metering.record_for_customer(booking.name, unit, 5, m, "meter.png", png)
		url = frappe.db.get_value("Rental Meter Reading", name, "photo")
		self.assertTrue(url)
		file = frappe.get_doc("File", {"file_url": url})
		self.assertEqual((file.is_private, file.attached_to_name), (1, name))
		self.assertEqual(api.history(m)[0]["photo"], url)
		plain = metering.record_for_customer(booking.name, unit, 6, m)
		self.assertFalse(frappe.db.get_value("Rental Meter Reading", plain, "photo"))

	def test_usage_report_rows(self):
		from frappe_rental.rental.report.rental_meter_usage import rental_meter_usage as rep

		c = self.contract(allowance_period="Monthly")
		booking, unit = self.book(rental_contract=c.name)
		self.meter(unit)
		self.read(booking, unit, 10, "2026-07-01 00:00")
		self.read(booking, unit, 75, "2026-07-20 00:00")
		_cols, rows = rep.execute({"contract": c.name, "from_date": "2026-07-01", "to_date": "2026-07-31"})
		self.assertEqual(
			[(r["unit"], r["from_reading"], r["to_reading"], r["used"]) for r in rows], [(unit, 10, 75, 65)]
		)

	def test_meter_reading_with_hours_in_one_step_bills_apart(self):
		"""F269 with timesheets: one entry carries hours and a reading; hours and extra use bill separately."""
		from frappe_rental.services.contracts import time_entry

		c = self.contract(allowance_period="Monthly")
		booking, unit = self.book(rental_contract=c.name)
		m = self.meter(unit)
		self.read(booking, unit, 0, "2026-07-01 00:00")
		self.assertEqual([x["name"] for x in time_entry.meters_for(contract=c.name)], [m])
		out = time_entry.log(
			contract=c.name,
			hours=2,
			day="2026-07-10",
			note="Service",
			readings=[{"meter": m, "reading": 150}],
		)
		reading = frappe.db.get_value(
			"Rental Meter Reading",
			{"meter": m, "reading": 150},
			["rental_timesheet", "rental_booking"],
			as_dict=True,
		)
		self.assertEqual(reading.rental_timesheet, out["name"])
		self.assertEqual(reading.rental_booking, booking.name)
		hours = frappe.get_all(
			"Rental Billable Event",
			filters={"rental_contract": c.name, "event_type": "Timesheet"},
			pluck="amount",
		)
		meter_bill = meter_periods.bill_period(c.name, "2026-07-15")
		overage = frappe.get_all(
			"Rental Billable Event",
			filters={"rental_contract": c.name, "event_type": "Overage"},
			fields=["name", "amount"],
		)
		self.assertEqual(
			[(e.name, flt(e.amount)) for e in overage], [(meter_bill, 100)]
		)  # 50 over x 2, no hours in it
		self.assertNotIn(100, [flt(h) for h in hours])
		with self.assertRaises(frappe.ValidationError):
			time_entry.log(contract=c.name, hours=1, readings=[{"meter": "MTR-NOPE", "reading": 1}])
