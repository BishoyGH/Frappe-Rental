"""Timesheets (F251 to F258): rate rules, contract draw-down, approval, unbilled hours, timer, parts."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, nowdate, random_string

from frappe_rental.services import time_entry, timesheets, visit_parts
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_provider as t45

MONDAY = t45.MONDAY


def rule(**kw):
	return frappe._dict({"hourly_rate": 0, "overtime_after_hours": 0, "overtime_multiplier": 1.5, **kw})


class TestTimesheets(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	_unit = t45.TestProvider.__dict__["_unit"]
	provider_unit = t45.TestProvider.__dict__["provider_unit"]
	booking = t45.TestProvider.__dict__["booking"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		t45.make_hourly_fixtures(cls.company)

	def tearDown(self):
		frappe.set_user("Administrator")
		settings = frappe.get_single("Rental Settings")
		settings.set("timesheet_rates", [])
		settings.timesheet_approval_required = 0
		settings.save()
		frappe.db.delete("Rental Timer")

	def set_rules(self, rows, approval=0):
		settings = frappe.get_single("Rental Settings")
		settings.set("timesheet_rates", rows)
		settings.timesheet_approval_required = approval
		settings.save()

	def provider_booking(self, start=f"{MONDAY} 09:00", end=f"{MONDAY} 12:00", **kw):
		unit = self.provider_unit()
		b = self.booking(unit, start, end)
		if kw:
			frappe.db.set_value("Rental Booking", b.name, kw)
			b.reload()
		b.submit()
		return b, unit

	_day = 0

	def sheet(self, booking, hours, rate=50, day=None):
		TestTimesheets._day += 1  # ERPNext refuses overlapping entries of one user: one day each
		day = day or add_days("2026-06-01", TestTimesheets._day)
		project = frappe.db.get_value("Project", {"rental_booking": booking})
		return frappe.get_doc(
			{
				"doctype": "Timesheet",
				"company": self.company,
				"time_logs": [
					{
						"project": project,
						"from_time": f"{day} 09:00:00",
						"hours": hours,
						"is_billable": 1,
						"billing_hours": hours,
						"billing_rate": rate,
					}
				],
			}
		).insert()

	def amounts(self, booking):
		return [
			flt(a)
			for a in frappe.get_all(
				"Rental Billable Event",
				filters={"rental_booking": booking, "event_type": "Timesheet", "status": ["!=", "Cancelled"]},
				pluck="amount",
			)
		]

	# F254
	def test_charge_rules(self):
		self.assertEqual(timesheets.charge(3, 150)["amount"], 150)
		self.assertEqual(timesheets.charge(3, 150, rule(hourly_rate=60))["amount"], 180)
		self.assertEqual(timesheets.charge(3, 150, rule(hourly_rate=60, minimum_hours=4))["amount"], 240)
		ot = timesheets.charge(10, 500, rule(hourly_rate=10, overtime_after_hours=8, overtime_multiplier=2))
		self.assertEqual(ot["amount"], 120)  # 10 h at 10, plus 2 h extra at the 2x premium
		visit = rule(hourly_rate=40, visit_fee=100, visit_included_hours=2)
		self.assertEqual(timesheets.charge(1.5, 0, visit)["amount"], 100)
		self.assertEqual(timesheets.charge(3.5, 0, visit)["amount"], 160)  # 100 + 1.5 h at 40
		self.assertEqual(timesheets.charge(3, 150, None, pooled=3)["amount"], 0)
		self.assertEqual(timesheets.charge(3, 150, None, pooled=1)["amount"], 100)

	def test_most_specific_rule_wins_and_is_billed(self):
		b, unit = self.provider_booking()
		self.set_rules(
			[
				{"hourly_rate": 10},
				{"rental_type": "T45 Shoot", "hourly_rate": 20},
				{"provider": unit, "hourly_rate": 70},
				{"provider": self.provider_unit(), "hourly_rate": 99},
			]
		)
		self.assertEqual(timesheets.rate_rule(b.name).hourly_rate, 70)
		self.sheet(b.name, 2, rate=1).submit()
		self.assertEqual(self.amounts(b.name), [140])
		event = frappe.get_all(
			"Rental Billable Event",
			filters={"rental_booking": b.name},
			fields=["hours", "hourly_rate", "provider", "description"],
		)[0]
		self.assertEqual((flt(event.hours), flt(event.hourly_rate), event.provider), (2, 70, unit))

	def test_per_visit_fee_from_settings(self):
		b, unit = self.provider_booking()
		self.set_rules([{"provider": unit, "visit_fee": 120, "visit_included_hours": 1, "hourly_rate": 30}])
		self.sheet(b.name, 3).submit()
		self.assertEqual(self.amounts(b.name), [180])  # 120 + 2 h at 30

	# F251
	def test_contract_hours_draw_down_and_overage(self):
		from frappe_rental.tests.test_calloff import TestCalloff

		b0, unit = self.provider_booking(start=f"{MONDAY} 13:00", end=f"{MONDAY} 14:00")
		active = TestCalloff.__dict__["active"]
		holder = frappe._dict(customer=self.customer)
		doc = active(
			holder,
			[{"allocation_type": "Provider time", "rental_unit": None, "capacity": 5, "exclusive": 0}],
		)
		row = doc.allocations[0].name
		b = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": self.customer,
				"rental_type": "T45 Shoot",
				"company": self.company,
				"from_datetime": f"{MONDAY} 09:00",
				"to_datetime": f"{MONDAY} 12:00",
				"rental_contract": doc.name,
				"contract_allocation": row,
				"lines": [
					{
						"rental_item": frappe.db.get_value("Rental Unit", unit, "rental_item"),
						"rental_unit": unit,
						"qty": 1,
					}
				],
			}
		).insert()
		b.submit()
		first = self.sheet(b.name, 3)
		first.submit()
		self.assertEqual(self.amounts(b.name), [])  # all 3 h come from the pool
		self.assertEqual(flt(frappe.db.get_value("Rental Contract Allocation", row, "hours_logged")), 3)
		self.assertEqual(timesheets.balance(doc.name)[0]["remaining"], 2)
		second = self.sheet(b.name, 4)
		second.submit()
		self.assertEqual(self.amounts(b.name), [100])  # 2 h left in the pool, 2 h over at 50
		self.assertEqual(timesheets.balance(doc.name)[0]["remaining"], 0)
		self.assertEqual(timesheets.bill(second), self.events(second))  # once per Timesheet
		self.assertEqual(flt(frappe.db.get_value("Rental Contract Allocation", row, "hours_logged")), 5)
		second.reload()
		second.cancel()
		self.assertEqual(self.amounts(b.name), [])
		self.assertEqual(timesheets.balance(doc.name)[0]["remaining"], 2)

	# contract-only time logging (batch X leftover)
	def test_hours_on_a_contract_without_a_booking(self):
		from frappe_rental.tests.test_calloff import TestCalloff

		active = TestCalloff.__dict__["active"]
		doc = active(
			frappe._dict(customer=self.customer),
			[{"allocation_type": "Provider time", "rental_unit": None, "capacity": 2, "exclusive": 0}],
		)
		self.set_rules([{"rental_contract": doc.name, "hourly_rate": 40}])
		self.assertIn(doc.name, [c["name"] for c in time_entry.my_contracts()])
		out = time_entry.log(contract=doc.name, hours=3, day="2026-07-01", note="On site")
		self.assertEqual(out["status"], "Submitted")
		# 2 h come from the contract's pool, the extra hour is billed at the contract's own rule
		events = frappe.get_all(
			"Rental Billable Event",
			filters={"rental_contract": doc.name, "event_type": "Timesheet"},
			fields=["amount", "hours", "rental_booking", "customer"],
		)
		self.assertEqual([(flt(e.amount), flt(e.hours), e.rental_booking) for e in events], [(40, 1, None)])
		self.assertEqual(events[0].customer, self.customer)
		self.assertEqual(timesheets.balance(doc.name)[0]["remaining"], 0)
		self.assertEqual(frappe.db.count("Project", {"rental_contract": doc.name}), 1)
		self.assertEqual(time_entry.totals("2026-07-01")["entries"][0]["rental_contract"], doc.name)
		self.assertEqual(timesheets.hours_lines([], contract=doc.name)[0]["hours"], 1)
		with self.assertRaises(frappe.ValidationError):
			time_entry.log(contract=doc.name, hours=1, parts=[{"item_code": "x", "qty": 1}])
		with self.assertRaises(frappe.DoesNotExistError):
			time_entry.log(contract="RC-NOPE", hours=1)
		ts = frappe.get_all(
			"Timesheet", {"customer": self.customer}, pluck="name", order_by="creation desc", limit=1
		)[0]
		frappe.get_doc("Timesheet", ts).cancel()  # gives the pool hours back and drops the charge
		self.assertEqual(timesheets.balance(doc.name)[0]["remaining"], 2)

	def events(self, ts):
		return frappe.get_all("Rental Billable Event", filters={"source_name": ts.name}, pluck="name")

	# F252, F255
	def agent(self):
		email = f"ts-{random_string(5).lower()}@example.com"
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "Ts",
				"send_welcome_email": 0,
				"roles": [{"role": "Rental Agent"}],
			}
		).insert()
		return user.name

	def test_time_entry_submits_and_totals(self):
		b, _unit = self.provider_booking()
		self.set_rules([{"hourly_rate": 50}])
		before = time_entry.totals(MONDAY)
		result = time_entry.log(b.name, hours=2, day=MONDAY, note="Shoot")
		self.assertEqual(result["status"], "Submitted")
		self.assertEqual(self.amounts(b.name), [100])
		totals = time_entry.totals(MONDAY)
		self.assertEqual(totals["day_hours"] - before["day_hours"], 2)
		self.assertEqual(totals["week_hours"] - before["week_hours"], 2)
		self.assertEqual(
			[e["rental_booking"] for e in totals["entries"] if e["timesheet"] == result["name"]], [b.name]
		)
		with self.assertRaises(frappe.ValidationError):
			time_entry.log(b.name, hours=0, day=MONDAY)
		with self.assertRaises(frappe.DoesNotExistError):
			time_entry.log("RB-NOPE", hours=1)

	def test_approval_flow(self):
		b, _unit = self.provider_booking()
		self.set_rules([{"hourly_rate": 50}], approval=1)
		user = self.agent()
		frappe.set_user(user)
		result = time_entry.log(b.name, hours=2, day=MONDAY)
		self.assertEqual(result["status"], "Pending approval")
		ts = frappe.get_doc("Timesheet", result["name"])
		self.assertEqual(ts.docstatus, 0)
		ts.flags.ignore_permissions = True  # reach our own guard, past the role check
		with self.assertRaises(frappe.ValidationError):
			ts.submit()  # not a manager
		with self.assertRaises(frappe.PermissionError):
			timesheets.approve(ts.name)
		frappe.set_user("Administrator")
		self.assertEqual([r["name"] for r in timesheets.pending_approvals()], [ts.name])
		timesheets.approve(ts.name)
		self.assertEqual(frappe.db.get_value("Timesheet", ts.name, "docstatus"), 1)
		self.assertEqual(self.amounts(b.name), [100])
		with self.assertRaises(frappe.ValidationError):
			timesheets.approve(ts.name)  # already decided
		frappe.set_user(user)
		second = time_entry.log(b.name, hours=1, day=MONDAY)
		frappe.set_user("Administrator")
		timesheets.reject(second["name"], "Wrong day")
		self.assertEqual(frappe.db.get_value("Timesheet", second["name"], "rental_approval"), "Rejected")
		self.assertEqual(self.amounts(b.name), [100])
		self.assertEqual(timesheets.pending_approvals(), [])
		# a manager's own entry is approved and submitted at once
		self.assertEqual(time_entry.log(b.name, hours=1, day=MONDAY)["status"], "Submitted")

	# F256
	def test_unbilled_hours_and_fix(self):
		b, _unit = self.provider_booking()
		ts = self.sheet(b.name, 2, day=add_days(nowdate(), -10))
		ts.submit()
		frappe.db.delete("Rental Billable Event", {"source_name": ts.name})
		frappe.db.set_value("Timesheet", ts.name, "rental_billed", 0)
		found = [r["name"] for r in timesheets.unbilled()]
		self.assertIn(ts.name, found)
		self.assertNotIn(ts.name, [r["name"] for r in timesheets.unbilled(days=30)])
		timesheets.bill_now(ts.name)
		self.assertEqual(self.amounts(b.name), [100])
		self.assertNotIn(ts.name, [r["name"] for r in timesheets.unbilled()])

	# F253
	def test_one_timer_per_user(self):
		b, _unit = self.provider_booking()
		self.set_rules([{"hourly_rate": 60}])
		self.assertIsNone(time_entry.timer_status())
		time_entry.timer_start(b.name, "Setup")
		self.assertEqual(time_entry.timer_status()["rental_booking"], b.name)
		with self.assertRaises(frappe.ValidationError):
			time_entry.timer_start(b.name)
		frappe.db.set_value(
			"Rental Timer", frappe.session.user, "started_at", frappe.utils.add_to_date(None, minutes=-30)
		)
		result = time_entry.timer_stop()
		self.assertAlmostEqual(result["hours"], 0.5, places=1)
		self.assertIsNone(time_entry.timer_status())
		with self.assertRaises(frappe.ValidationError):
			time_entry.timer_stop()
		self.assertEqual(len(self.amounts(b.name)), 1)
		time_entry.timer_start(b.name)
		time_entry.timer_discard()
		self.assertIsNone(time_entry.timer_status())

	def test_timer_stop_does_not_collide_with_a_manual_entry(self):
		"""Manual entries run from 9:00 and a timer runs in real time: the timer entry moves after the overlap."""
		b, _unit = self.provider_booking()
		self.set_rules([{"hourly_rate": 60}])
		day = frappe.utils.add_to_date(frappe.utils.now_datetime(), days=40)  # clear of other tests' entries
		time_entry.log(
			b.name,
			from_time=frappe.utils.add_to_date(day, hours=-2),
			to_time=frappe.utils.add_to_date(day, hours=2),
		)
		time_entry.timer_start(b.name)
		frappe.db.set_value(
			"Rental Timer", frappe.session.user, "started_at", frappe.utils.add_to_date(day, minutes=-30)
		)
		result = (
			time_entry.timer_stop()
		)  # starts inside the manual entry: moved after it, not an OverlapError
		self.assertAlmostEqual(result["hours"], 1 / 60, places=2)

	# F258
	def stock_item(self, qty=10):
		code = f"T258-{random_string(5)}"
		warehouse = frappe.db.get_value("Warehouse", {"company": self.company, "is_group": 0})
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 1,
				"standard_rate": 12,
			}
		).insert()
		se = frappe.new_doc("Stock Entry")
		se.update(
			{"stock_entry_type": "Material Receipt", "purpose": "Material Receipt", "company": self.company}
		)
		se.append("items", {"item_code": code, "qty": qty, "t_warehouse": warehouse, "basic_rate": 5})
		se.insert()
		se.submit()
		return code, warehouse

	def test_parts_issue_stock_and_bill_once(self):
		b, _unit = self.provider_booking()
		code, warehouse = self.stock_item()
		name = visit_parts.add(b.name, code, 3, warehouse)
		out = visit_parts.issue(name)
		self.assertTrue(out["stock_entry"])
		self.assertEqual(visit_parts.issue(name), out)  # once per part
		bin_qty = frappe.db.get_value("Bin", {"item_code": code, "warehouse": warehouse}, "actual_qty")
		self.assertEqual(flt(bin_qty), 7)
		events = frappe.get_all(
			"Rental Billable Event",
			filters={"rental_booking": b.name, "event_type": "Parts"},
			fields=["amount"],
		)
		self.assertEqual([flt(e.amount) for e in events], [36])
		with self.assertRaises(frappe.ValidationError):
			visit_parts.cancel(name)  # issued
		with self.assertRaises(frappe.ValidationError):
			visit_parts.add(b.name, code, 0, warehouse)

	def test_parts_on_a_timesheet_issue_at_submit(self):
		b, _unit = self.provider_booking()
		code, warehouse = self.stock_item()
		ts = self.sheet(b.name, 1)
		name = visit_parts.add(b.name, code, 2, warehouse, timesheet=ts.name)
		self.assertEqual(frappe.db.get_value("Rental Visit Part", name, "status"), "Pending")
		ts.submit()
		self.assertEqual(frappe.db.get_value("Rental Visit Part", name, "status"), "Issued")
		self.assertEqual(
			len(
				frappe.get_all(
					"Rental Billable Event", filters={"rental_booking": b.name, "event_type": "Parts"}
				)
			),
			1,
		)

	# F257
	def test_hours_detail_for_the_portal_and_invoice_text(self):
		b, unit = self.provider_booking()
		self.set_rules([{"provider": unit, "hourly_rate": 70}])
		self.sheet(b.name, 2).submit()
		lines = timesheets.hours_lines([b.name])
		self.assertEqual(len(lines), 1)
		self.assertEqual(
			(flt(lines[0]["hours"]), flt(lines[0]["hourly_rate"]), flt(lines[0]["amount"])), (2, 70, 140)
		)
		unit_name = frappe.db.get_value("Rental Unit", unit, "unit_name")
		self.assertEqual(lines[0]["provider_name"], unit_name)
		description = frappe.db.get_value(
			"Rental Billable Event", {"rental_booking": b.name, "event_type": "Timesheet"}, "description"
		)
		self.assertIn(unit_name, description)  # becomes the invoice line text
		self.assertEqual(timesheets.hours_lines([]), [])

	def test_parts_logged_with_hours_are_issued_on_submit(self):
		b, _unit = self.provider_booking()
		code, warehouse = self.stock_item()
		result = time_entry.log(
			b.name, hours=1, day=MONDAY, parts=[{"item_code": code, "qty": 2, "warehouse": warehouse}]
		)
		parts = visit_parts.for_booking(b.name)
		self.assertEqual(
			[(p.item_code, p.status, p.timesheet) for p in parts], [(code, "Issued", result["name"])]
		)

	# rate rules screen (batch X leftover)
	def test_rate_rules_are_saved_and_used(self):
		out = timesheets.save_rate_rules(
			[{"rental_type": "T45 Shoot", "hourly_rate": 33}, {"visit_fee": 90, "visit_included_hours": 2}]
		)
		self.assertEqual([r["hourly_rate"] for r in out], [33, 0])
		self.assertEqual(out[0]["overtime_multiplier"], 1.5)
		b, _unit = self.provider_booking()
		self.assertEqual(timesheets.rate_rule(b.name).hourly_rate, 33)
		with self.assertRaises(frappe.ValidationError):
			timesheets.save_rate_rules([{"hourly_rate": -1}])
		with self.assertRaises(frappe.ValidationError):
			timesheets.save_rate_rules([{"rental_type": "T45 Shoot"}])  # no rate at all
		self.assertEqual(timesheets.save_rate_rules([]), [])
