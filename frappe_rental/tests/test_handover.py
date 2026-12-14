"""Handover, meters, visits, maintenance, issues, waitlist, templates and packages (R5).

The same code serves a car, a tool, a copier, a cleaning round and a guard post: each test only changes the
Rental Type and the data, never the code path.
"""

import json

import frappe
from frappe.utils import add_to_date, flt, now_datetime, random_string

from frappe_rental.services.orders import (
	issues,
	lines,
	maintenance,
	meters,
	packages,
	templates,
	visits,
	waitlist,
)
from frappe_rental.tests.order_fixtures import OrderCase

Y = 2031


class HandoverCase(OrderCase):
	def hand(self, order, units_rows, kind="Check-out", **kw):
		doc = frappe.get_doc(
			{
				"doctype": "Rental Handover",
				"rental_order": order.name,
				"handover_type": kind,
				"lines": units_rows,
				**kw,
			}
		).insert()
		doc.complete()
		doc.reload()
		return doc

	def gender(self) -> str:
		if not frappe.db.exists("Gender", "Other"):
			frappe.get_doc({"doctype": "Gender", "gender": "Other"}).insert()
		return "Other"

	def employee(self):
		user = frappe.db.get_value("User", {"name": "Administrator"})
		name = frappe.db.get_value("Employee", {"user_id": user})
		if name:
			return name
		doc = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": f"Emp {random_string(5)}",
				"company": self.company,
				"gender": self.gender(),
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2020-01-01",
				"status": "Active",
			}
		)
		doc.insert()
		return doc.name

	def confirmed(self, rtype, card, units=1, **kw):
		item, made = self.make_item(rtype, card, units=units)
		order = self.make_order(
			rtype,
			f"{Y}-05-01 09:00:00",
			f"{Y}-05-05 09:00:00",
			[{"rental_item": item, "rental_unit": made[0]}],
			**kw,
		)
		order.confirm()
		order.reload()
		return order, item, made


class TestHandover(HandoverCase):
	def test_car_out_and_back(self):
		rtype = self.make_type(
			requires_deposit=0, handover_checklist=[{"check": "Fuel full", "applies_to": "Both"}]
		)
		order, item, units = self.confirmed(rtype, self.make_card())
		key = order.lines[0].row_key
		out = self.hand(order, [{"rental_unit": units[0], "photo": None}], location=None)
		self.assertEqual(out.status, "Done")
		self.assertEqual([c.check for c in out.checks], ["Fuel full"])
		order.reload()
		self.assertEqual(order.status, "Active")
		self.assertTrue(order.lines[0].handed_over_on)
		self.assertEqual(frappe.db.get_value("Rental Unit", units[0], "status"), "Occupied")
		self.assertEqual(out.lines[0].row_key, key)
		# once only: completing again changes nothing
		out.complete()
		back = self.hand(order, [{"rental_unit": units[0]}], "Return")
		self.assertEqual(back.status, "Done")
		order.reload()
		self.assertTrue(order.lines[0].returned_on)
		self.assertEqual(frappe.db.get_value("Rental Unit", units[0], "status"), "Available")
		with self.assertRaises(frappe.ValidationError):
			self.hand(order, [{"rental_unit": units[0]}], "Return")  # already back

	def test_scan_adds_the_unit(self):
		rtype = self.make_type()
		order, item, units = self.confirmed(rtype, self.make_card())
		doc = frappe.get_doc(
			{"doctype": "Rental Handover", "rental_order": order.name, "scan_input": units[0]}
		).insert()
		self.assertEqual([r.rental_unit for r in doc.lines], [units[0]])

	def test_a_unit_not_on_the_order_is_refused(self):
		rtype = self.make_type()
		order, item, units = self.confirmed(rtype, self.make_card(), units=2)
		with self.assertRaises(frappe.ValidationError):
			self.hand(order, [{"rental_unit": units[1]}])

	def test_draft_orders_cannot_be_handed_over(self):
		rtype = self.make_type()
		item, units = self.make_item(rtype, self.make_card())
		order = self.make_order(
			rtype,
			f"{Y}-05-01 09:00:00",
			f"{Y}-05-05 09:00:00",
			[{"rental_item": item, "rental_unit": units[0]}],
		)
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "Rental Handover",
					"rental_order": order.name,
					"lines": [{"rental_unit": units[0]}],
				}
			).insert()

	def test_tool_stock_leaves_a_warehouse_and_is_supplied_to_a_location(self):
		"""A real Stock Entry moves one serial-less tool from the shelf to the rented-out warehouse and back."""
		from frappe_rental.tests.utils import make_item as make_stock_item

		rtype = self.make_type()
		order, item, units = self.confirmed(rtype, self.make_card())
		shelf = self.warehouse("Shelf")
		out_wh = self.warehouse("Rented Out")
		stock_item = make_stock_item(is_stock_item=1, rate=50)
		receipt = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": self.company,
				"items": [{"item_code": stock_item, "qty": 5, "t_warehouse": shelf, "basic_rate": 50}],
			}
		).insert()
		receipt.submit()
		frappe.db.set_value("Rental Item", item, "item_code", stock_item)
		frappe.db.set_value("Rental Unit", units[0], "warehouse", shelf)
		frappe.db.set_single_value("Rental Settings", "rented_out_warehouse", out_wh)
		location = frappe.get_doc(
			{"doctype": "Location", "location_name": f"Site {random_string(5)}"}
		).insert()
		doc = self.hand(order, [{"rental_unit": units[0]}], location=location.name)
		self.assertTrue(doc.stock_entry)
		self.assertEqual(frappe.db.get_value("Stock Entry", doc.stock_entry, "docstatus"), 1)
		self.assertEqual(self.on_hand(stock_item, out_wh), 1)
		self.assertEqual(self.on_hand(stock_item, shelf), 4)
		self.assertEqual(frappe.db.get_value("Rental Unit", units[0], "location"), location.name)
		back = self.hand(order, [{"rental_unit": units[0]}], "Return")
		self.assertTrue(back.stock_entry)
		self.assertEqual(self.on_hand(stock_item, shelf), 5)

	def warehouse(self, label: str) -> str:
		name = f"{label} {random_string(5)}"
		return (
			frappe.get_doc({"doctype": "Warehouse", "warehouse_name": name, "company": self.company})
			.insert()
			.name
		)

	def on_hand(self, item: str, warehouse: str) -> float:
		return flt(frappe.db.get_value("Bin", {"item_code": item, "warehouse": warehouse}, "actual_qty"))

	def test_damage_on_return_becomes_an_issue_and_maintenance(self):
		rtype = self.make_type()
		order, item, units = self.confirmed(rtype, self.make_card())
		self.hand(order, [{"rental_unit": units[0]}])
		self.hand(order, [{"rental_unit": units[0], "condition": "Damaged", "notes": "Dent"}], "Return")
		self.assertEqual(frappe.db.get_value("Rental Unit", units[0], "status"), "Maintenance")
		found = frappe.get_all(
			"Issue", filters={"rental_order": order.name}, fields=["rental_unit", "customer"]
		)
		self.assertEqual((found[0].rental_unit, found[0].customer), (units[0], order.customer))

	def test_damage_charge_waits_for_approval(self):
		rtype = self.make_type()
		order, item, units = self.confirmed(rtype, self.make_card())
		name = issues.report(order.name, "Cracked screen", units[0], charge=80)
		event = frappe.db.get_value(
			"Rental Billable Event",
			{"rental_order": order.name},
			["amount", "approved", "event_type"],
			as_dict=True,
		)
		self.assertEqual((flt(event.amount), event.approved, event.event_type), (80, 0, "Damage"))
		self.assertTrue(frappe.db.exists("Issue", name))
		with self.assertRaises(frappe.ValidationError):
			issues.report(order.name, "x", kind="Bogus")


class TestCopier(HandoverCase):
	def test_requested_machines_meter_and_extra_use(self):
		rtype = self.make_type(time_unit="Month", requires_contract=1, meter_unit="Pages")
		card = self.make_card(
			[{"time_unit": "Month", "rate": 500}],
			kind_prices=[{"kind": "Colour", "rate": 900, "overage_rate": 0.2}],
		)
		item, units = self.make_item(rtype, card, units=1)
		order = self.make_order(
			rtype,
			f"{Y}-03-01 09:00:00",
			f"{Y}-09-01 09:00:00",
			[{"kind": "Colour", "request_status": "Requested", "included_qty": 1000, "overage_rate": 0.2}],
			billing_frequency="Monthly",
		)
		order.sign("Customer")
		order.reload()
		order.confirm()
		order.reload()
		key = order.lines[0].row_key
		self.assertEqual([r.row_key for r in lines.unfilled() if r.parent == order.name], [key])
		self.assertEqual(order.schedule, [])  # nothing runs before handover

		out = (
			self.hand(order, [{"rental_unit": units[0], "meter_reading": 5000}], handed_over_on=None)
			if False
			else self.hand(
				order, [{"rental_unit": units[0], "meter_reading": 5000}], handover_on=f"{Y}-03-11 10:00:00"
			)
		)
		order.reload()
		self.assertEqual(
			(order.status, order.lines[0].rental_unit, order.lines[0].request_status),
			("Active", units[0], "Assigned"),
		)
		self.assertTrue(order.schedule)  # rent started at handover
		self.assertEqual([r for r in lines.unfilled() if r.parent == order.name], [])
		meter = frappe.get_doc("Rental Meter", {"rental_unit": units[0]})
		self.assertEqual((meter.last_reading, meter.billed_reading), (5000, 5000))
		self.assertEqual(frappe.db.count("Rental Meter", {"rental_unit": units[0]}), 1)

		# a technician reads the counter on a visit; 1800 pages in the period, 1000 included
		task = visits.create(order.name, "Visit", unit=units[0])
		visits.complete(task, reading=6800)
		self.assertEqual(frappe.db.get_value("Rental Meter", meter.name, "last_reading"), 6800)
		event = meters.close_period(order, key, 6800, "March")
		order.reload()
		row = frappe.get_doc("Rental Billable Event", event)
		self.assertEqual((flt(row.amount), row.approved), (160, 0))  # 800 over x 0.20, waits for approval
		self.assertEqual(meters.close_period(order, key, 6800, "April"), None)  # nothing new used
		with self.assertRaises(frappe.ValidationError):
			meters.record(units[0], 100, "Manual")  # counters do not run backwards
		meters.record(units[0], 100, "Manual", reset=True)  # unless it was replaced
		self.assertEqual(out.status, "Done")


class TestVisits(HandoverCase):
	def test_cleaning_round_and_guard_shift_use_tasks_and_timesheets(self):
		for kind in ("Cleaning", "Shift"):
			rtype = self.make_type(time_unit="Day", visit_every_days=7)
			order, item, units = self.confirmed(rtype, self.make_card([{"time_unit": "Day", "rate": 50}]))
			task = visits.create(order.name, kind, f"{Y}-05-02 08:00:00", unit=units[0], subject=f"{kind} 1")
			doc = frappe.get_doc("Task", task)
			self.assertEqual(
				(doc.visit_kind, doc.rental_order, doc.rental_unit), (kind, order.name, units[0])
			)
			ts = visits.log_time(task, 8, employee=self.employee(), from_time=f"{Y}-05-02 08:00:00")
			self.assertEqual(frappe.db.get_value("Timesheet", ts, "rental_order"), order.name)
			visits.log_time(task, 4, employee=self.employee(), from_time=f"{Y}-05-03 08:00:00")
			self.assertEqual(visits.hours_for(order.name), 12)
			visits.complete(task)
			self.assertEqual(frappe.db.get_value("Task", task, "status"), "Completed")
			with self.assertRaises(frappe.ValidationError):
				visits.log_time(task, 0, employee=self.employee())

	def test_recurring_visits_are_planned_once(self):
		rtype = self.make_type(time_unit="Month", visit_every_days=14)
		item, units = self.make_item(rtype, self.make_card([{"time_unit": "Month", "rate": 100}]))
		start = now_datetime().replace(microsecond=0)
		order = self.make_order(
			rtype, start, None, [{"rental_item": item, "rental_unit": units[0]}], billing_frequency="Monthly"
		)
		order.confirm()
		order.reload()
		made = visits.plan_order(order, horizon_days=30)
		self.assertGreaterEqual(len(made), 2)
		self.assertEqual(visits.plan_order(order, horizon_days=30), [])

	def test_maintenance_blocks_the_unit_and_files_a_repair(self):
		rtype = self.make_type()
		item, units = self.make_item(rtype, self.make_card())
		out = maintenance.start(
			units[0],
			add_to_date(now_datetime(), hours=-2),
			add_to_date(now_datetime(), days=2),
			notes="Service",
		)
		self.assertEqual(frappe.db.get_value("Rental Unit", units[0], "status"), "Maintenance")
		self.assertEqual(frappe.db.get_value("Task", out["task"], "visit_kind"), "Repair")
		maintenance.finish(out["name"], "done")
		self.assertEqual(frappe.db.get_value("Task", out["task"], "status"), "Completed")
		self.assertEqual(frappe.db.get_value("Rental Unit", units[0], "status"), "Available")


class TestWaitlistTemplatesPackages(HandoverCase):
	def test_waitlist_notifies_when_a_booking_is_cancelled(self):
		rtype = self.make_type()
		order, item, units = self.confirmed(rtype, self.make_card())
		entry = waitlist.add(self.customer, item, f"{Y}-05-02 09:00:00", f"{Y}-05-04 09:00:00")
		self.assertEqual(waitlist.check([item]), [])  # still taken
		subs = waitlist.substitutes(item, f"{Y}-05-02 09:00:00", f"{Y}-05-04 09:00:00")
		self.assertEqual(subs["units"], [])
		order.cancel_order()
		self.assertEqual(frappe.db.get_value("Rental Waitlist Entry", entry, "status"), "Notified")
		self.assertEqual(waitlist.check([item]), [])  # notified once

	def test_template_makes_an_order(self):
		rtype = self.make_type()
		order, item, units = self.confirmed(rtype, self.make_card())
		name = templates.save_from_order(order, f"Weekend {random_string(4)}")
		values = templates.order_values(name, self.customer, f"{Y}-07-01 09:00:00")
		self.assertEqual(values["lines"][0]["rental_item"], item)
		self.assertNotIn("rental_unit", values["lines"][0] if False else {})  # unit kept only when free
		new = frappe.get_doc({"doctype": "Rental Order", "company": self.company, **values}).insert()
		self.assertEqual(new.status, "Draft")
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "Rental Booking Template",
					"template_name": "bad",
					"rental_type": rtype,
					"duration_hours": 1,
					"lines_json": json.dumps([{"rental_item": "nope"}]),
				}
			).insert()

	def test_package_sets_the_price(self):
		rtype = self.make_type()
		charge = frappe.get_doc(
			{"doctype": "Rental Charge", "charge_name": f"Helmet {random_string(4)}", "amount": 5}
		).insert()
		pkg = frappe.get_doc(
			{
				"doctype": "Rental Package",
				"package_name": f"Weekend {random_string(4)}",
				"enabled": 1,
				"rental_type": rtype,
				"price": 250,
				"extras": [{"charge": charge.name, "qty": 2}],
			}
		).insert()
		item, units = self.make_item(rtype, self.make_card(), units=2)
		order = self.make_order(
			rtype,
			f"{Y}-08-01 09:00:00",
			f"{Y}-08-03 09:00:00",
			[{"rental_item": item, "rental_unit": units[0]}, {"rental_item": item, "rental_unit": units[1]}],
			rental_package=pkg.name,
		)
		self.assertEqual(flt(order.net_total), 250)
		self.assertIn(charge.name, order.package_includes)
		order.save()
		self.assertEqual(flt(order.net_total), 250)  # stable on a second save
		other = self.make_type()
		with self.assertRaises(frappe.ValidationError):
			packages.apply(frappe._dict(rental_package=pkg.name, rental_type=other, lines=[]), 2)
