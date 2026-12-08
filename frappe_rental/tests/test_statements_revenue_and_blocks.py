"""F054 self-billing statements, F053 revenue recognition, F013 blocks."""

from unittest import mock

import frappe
from frappe.utils import flt

from frappe_rental.api import blocks as blocks_api
from frappe_rental.api import contract_ops as ops_api
from frappe_rental.services.billing import provider_payouts, revenue_recognition
from frappe_rental.tests import test_allocations as t42
from frappe_rental.tests import test_provider as t45


class TestStatementsRevenueAndBlocks(t42.TestAllocations):
	provider_unit = t45.TestProvider.__dict__["provider_unit"]
	_unit = t45.TestProvider.__dict__["_unit"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		t45.make_hourly_fixtures(cls.company)

	def tearDown(self):
		frappe.set_user("Administrator")

	# F054
	def test_self_billing_statement_and_csv(self):
		unit = self.provider_unit()
		frappe.db.set_value("Rental Unit", unit, "commission_percent", 10)
		lines = [{"booking": "B9", "customer": "C", "date": "2026-05-02", "amount": 200.0}]
		with mock.patch.object(provider_payouts, "_lines", return_value=lines):
			name = ops_api.create_payout(unit, "2026-05-01", "2026-05-31")["name"]
		doc = ops_api.payout_document(name)
		self.assertEqual((doc["gross"], doc["commission"], doc["net"]), (200.0, 20.0, 180.0))
		self.assertIn("Net payable", doc["csv"])
		self.assertIn("180.00", doc["csv"])
		self.assertEqual([r["name"] for r in ops_api.payout_list(unit)], [name])
		self.assertEqual(ops_api.payout_list(unit, "Paid"), [])
		self.assertEqual(provider_payouts.my_statements("nobody@example.com"), [])

	# F053
	def test_revenue_schedule_splits_by_month_and_adds_up(self):
		unit = self.unit()
		b = self.booking(unit)
		frappe.db.set_value(
			"Rental Booking",
			b.name,
			{"from_datetime": "2026-01-20 10:00", "to_datetime": "2026-03-10 10:00", "net_total": 1000},
		)
		out = revenue_recognition.schedule(b.name)
		self.assertEqual(out["days"], 49)
		self.assertEqual([m["month"] for m in out["months"]], ["2026-01", "2026-02", "2026-03"])
		self.assertEqual([m["days"] for m in out["months"]], [12, 28, 9])
		self.assertEqual(flt(sum(m["amount"] for m in out["months"]), 2), 1000)
		self.assertEqual(revenue_recognition.recognised_to(b.name, "2026-01-31"), flt(1000 * 12 / 49, 2))
		self.assertEqual(revenue_recognition.recognised_to(b.name, "2026-12-31"), 1000)
		self.assertEqual(revenue_recognition.recognised_to(b.name, "2025-12-31"), 0)

	def test_deferred_report_skips_short_stays(self):
		unit = self.unit()
		b = self.booking(unit)
		frappe.db.set_value(
			"Rental Booking",
			b.name,
			{"from_datetime": "2026-01-20 10:00", "to_datetime": "2026-03-10 10:00", "net_total": 490},
		)
		frappe.db.set_value("Rental Booking", b.name, {"status": "Confirmed", "docstatus": 1})
		rep = blocks_api.deferred_revenue("2026-02-15", 28)
		row = next(r for r in rep["bookings"] if r["booking"] == b.name)
		self.assertEqual(row["recognised"], 270)  # 27 nights of 49 at 10 a night
		self.assertEqual(row["deferred"], 220)
		short = blocks_api.deferred_revenue("2026-02-15", 90)
		self.assertFalse([r for r in short["bookings"] if r["booking"] == b.name])

	# F013
	def test_block_create_reports_clashes_and_remove(self):
		unit = self.unit()
		b = self.booking(unit, "2026-06-10 10:00", "2026-06-12 10:00")
		frappe.db.set_value("Rental Booking", b.name, "status", "Confirmed")
		out = blocks_api.create_block(unit, "Maintenance", "2026-06-11 00:00", "2026-06-13 00:00", "Pump")
		self.assertEqual([c["name"] for c in out["clashes"]], [b.name])
		listed = blocks_api.block_list("2026-06-01 00:00", "2026-06-30 00:00", unit)
		self.assertEqual([r["name"] for r in listed], [out["name"]])
		clear = blocks_api.create_block(unit, "Cleaning", "2026-07-01 00:00", "2026-07-02 00:00")
		self.assertEqual(clear["clashes"], [])
		with self.assertRaises(frappe.ValidationError):
			blocks_api.create_block(unit, "Cleaning", "2026-07-05 00:00", "2026-07-04 00:00")
		blocks_api.remove_block(out["name"])
		self.assertFalse(frappe.db.exists("Rental Block", out["name"]))
