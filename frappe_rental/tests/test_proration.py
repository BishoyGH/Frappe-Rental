"""Proration (F041)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import proration


class TestProration(FrappeTestCase):
	def test_mid_cycle_start_and_end(self):
		self.assertEqual(proration.prorate(300, "2030-04-01", "2030-04-30"), 300)
		self.assertEqual(proration.prorate(300, "2030-04-01", "2030-04-30", "2030-04-21"), 100)
		self.assertEqual(proration.prorate(300, "2030-04-01", "2030-04-30", to_date="2030-04-10"), 100)
		self.assertEqual(proration.prorate(300, "2030-04-01", "2030-04-30", "2030-05-02"), 0)

	def test_plan_change_adds_up(self):
		out = proration.plan_change(300, 600, "2030-04-01", "2030-04-30", "2030-04-11")
		self.assertEqual(out["old_part"], 100)
		self.assertEqual(out["new_part"], 400)
		self.assertEqual(out["total"], 500)

	def test_bad_inputs(self):
		with self.assertRaises(frappe.ValidationError):
			proration.period_days("2030-04-30", "2030-04-01")
		with self.assertRaises(frappe.ValidationError):
			proration.plan_change(1, 2, "2030-04-01", "2030-04-30", "2030-04-01")
