"""Amendment history, auto-assign, depreciation, anomalies, ID masking, maintenance cost (F006, F016, F171, F220, F222, F246)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import analytics as analytics_api
from frappe_rental.api import booking as booking_api
from frappe_rental.api import unit as unit_api
from frappe_rental.services.core import unit_assign, unit_lifecycle
from frappe_rental.services.operations import anomalies, events
from frappe_rental.services.setup import pii
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27


class TestAmendmentHistoryAndAssetOps(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	book = t27.TestHandover.book

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		frappe.set_user("Administrator")

	def test_amendment_history_shows_field_and_line_changes(self):
		import json

		booking, _unit = self.book("None", start="2032-01-01 10:00", end="2032-01-03 10:00")
		frappe.get_doc(
			{
				"doctype": "Version",
				"ref_doctype": "Rental Booking",
				"docname": booking.name,
				"data": json.dumps(
					{
						"changed": [["net_total", 100, 150]],
						"added": [["lines", {"name": "x", "rental_item": "Boat", "qty": 1}]],
						"removed": [],
						"row_changed": [["lines", 1, "r1", [["qty", 1, 2]]]],
					}
				),
			}
		).insert(ignore_permissions=True)
		out = booking_api.amendment_history(booking.name)
		entry = next(e for e in out if e["fields"])
		self.assertEqual(entry["fields"], [{"field": "net_total", "old": 100, "new": 150}])
		self.assertEqual([r["change"] for r in entry["rows"]], ["added", "edited"])
		self.assertEqual(entry["rows"][0]["values"], {"rental_item": "Boat", "qty": 1})

	def test_auto_assign_least_waste_and_preferred_location(self):
		booking, unit = self.book("None", start="2032-02-10 10:00", end="2032-02-12 10:00")
		item = frappe.db.get_value("Rental Unit", unit.name, "rental_item")
		other = frappe.get_doc(
			{"doctype": "Rental Unit", "unit_name": "T-O far", "rental_item": item}
		).insert()
		# a window right after the booked one: the busy unit leaves the smaller gap, but it is only free if
		# not overlapping, so ask for 12th to 13th.
		ranked = unit_assign.rank(item, "2032-02-12 10:00:00", "2032-02-13 10:00:00", "least_waste")
		self.assertEqual(ranked[0], unit.name)
		self.assertIn(other.name, ranked)
		used = unit_assign.rank(item, "2032-02-12 10:00:00", "2032-02-13 10:00:00", "least_used")
		self.assertEqual(used[0], other.name)
		self.assertEqual(
			unit_api.best_unit(item, "2032-02-12 10:00:00", "2032-02-13 10:00:00")["best"], unit.name
		)
		with self.assertRaises(frappe.ValidationError):
			unit_assign.rank(item, "2032-02-12 10:00:00", "2032-02-13 10:00:00", "nope")

	def test_depreciation_and_sale(self):
		_b, unit = self.book("None", start="2032-03-01 10:00", end="2032-03-02 10:00")
		frappe.db.set_value(
			"Rental Unit",
			unit.name,
			{
				"purchase_cost": 12000,
				"purchase_date": "2030-01-15",
				"useful_life_years": 4,
				"salvage_value": 2000,
			},
		)
		now = unit_lifecycle.book_value(unit.name, "2031-01-15")
		self.assertEqual((now["depreciation"], now["book_value"]), (2500.0, 9500.0))
		self.assertEqual(unit_lifecycle.book_value(unit.name, "2040-01-01")["book_value"], 2000.0)
		self.assertEqual(len(unit_api.depreciation(unit.name)["schedule"]), 4)
		sale = unit_api.sell_unit(unit.name, 9000, "2031-01-15")
		self.assertEqual(sale["gain"], -500.0)
		self.assertEqual(frappe.db.get_value("Rental Unit", unit.name, "status"), "Retired")
		with self.assertRaises(frappe.ValidationError):
			unit_lifecycle.sell(unit.name, 1)

	def test_discount_anomaly_fires_once(self):
		booking, _unit = self.book("None", start="2032-04-01 10:00", end="2032-04-02 10:00")
		frappe.db.set_value("Rental Booking Line", {"parent": booking.name}, "discount_pct", 45)
		frappe.db.set_single_value("Rental Settings", "anomaly_discount_pct", 30)
		first = anomalies.run(days=2)
		self.assertTrue(first)
		self.assertEqual(anomalies.run(days=2), [])
		self.assertTrue(
			frappe.db.exists(
				"Rental Event Log", {"event": "anomaly_detected", "reference_name": booking.name}
			)
		)
		self.assertIn("anomaly_detected", events.EVENTS)

	def test_id_masking_and_reveal_log(self):
		self.assertEqual(pii.mask("A1234567"), "••••4567")
		self.assertEqual(pii.mask("123"), "•••")
		booking, _unit = self.book("None", start="2032-05-01 10:00", end="2032-05-02 10:00")
		ci = frappe.get_doc(
			{
				"doctype": "Rental Check In",
				"rental_booking": booking.name,
				"customer": booking.customer,
				"id_type": "Passport",
				"id_number": "P9988776",
			}
		).insert()
		self.assertEqual(pii.masked("Rental Check In", ci.name)["id_number"], "••••8776")
		with self.assertRaises(frappe.ValidationError):
			pii.reveal("Rental Check In", ci.name, "id_number", " ")
		self.assertEqual(pii.reveal("Rental Check In", ci.name, "id_number", "Police request"), "P9988776")
		self.assertEqual(len(pii.reveal_log("Rental Check In", ci.name)), 1)
		with self.assertRaises(frappe.ValidationError):
			pii.reveal("Rental Check In", ci.name, "note", "x")

	def test_maintenance_cost_rollup(self):
		_b, unit = self.book("None", start="2032-06-01 10:00", end="2032-06-02 10:00")
		for cost in (100, 50):
			frappe.get_doc(
				{
					"doctype": "Rental Housekeeping Task",
					"rental_unit": unit.name,
					"task_type": "Maintenance",
					"status": "Done",
					"completed_on": "2032-07-10 12:00:00",
					"cost": cost,
				}
			).insert()
		out = analytics_api.maintenance_cost("2032-07-01", "2032-07-31")
		row = next(r for r in out["by_unit"] if r["unit"] == unit.name)
		self.assertEqual((row["tasks"], row["cost"], row["average"]), (2, 150.0, 75.0))
		self.assertEqual(out["by_month"], [{"month": "2032-07", "cost": 150.0}])
