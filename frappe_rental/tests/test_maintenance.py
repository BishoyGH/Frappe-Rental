"""Preventive maintenance plans (F219)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.services.operations import housekeeping, maintenance
from frappe_rental.tests import test_allocations as t42
from frappe_rental.tests import test_erpnext_sync as t16


class TestMaintenance(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	unit = t42.TestAllocations.unit

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def plan(self, **kw):
		values = {
			"doctype": "Rental Maintenance Plan",
			"title": "Oil and filter",
			"rental_unit": self.unit(),
			"interval_days": 30,
			"last_done": add_days(nowdate(), -29),
		}
		values.update(kw)
		return frappe.get_doc(values).insert()

	def test_due_plan_opens_one_task_then_reschedules_on_completion(self):
		plan = self.plan()
		self.assertEqual(str(plan.next_due), add_days(nowdate(), 1))
		self.assertEqual(maintenance.run(nowdate()), [])  # not due yet
		made = maintenance.run(add_days(nowdate(), 1))
		self.assertEqual(len(made), 1)
		self.assertEqual(maintenance.run(add_days(nowdate(), 1)), [])  # one open task at most
		task = frappe.get_doc("Rental Housekeeping Task", made[0])
		self.assertEqual(
			(task.task_type, task.maintenance_plan, task.rental_unit),
			("Maintenance", plan.name, plan.rental_unit),
		)
		housekeeping.complete(task.name, "done")
		plan.reload()
		self.assertEqual(str(plan.last_done), nowdate())
		self.assertEqual(str(plan.next_due), add_days(nowdate(), 30))

	def test_lead_days_cancelled_task_and_disabled_plan(self):
		early = self.plan(lead_days=5)  # due tomorrow, task opens 5 days before
		self.assertEqual(len(maintenance.run(nowdate())), 1)
		task = maintenance.open_task(early.name)
		frappe.db.set_value("Rental Housekeeping Task", task, "status", "Cancelled")
		early.reload()
		self.assertEqual(str(early.next_due), add_days(nowdate(), 1))  # cancelling leaves it due
		self.assertEqual(len(maintenance.run(nowdate())), 1)  # a new task opens
		off = self.plan(enabled=0)
		self.assertNotIn(
			off.name,
			[
				frappe.db.get_value("Rental Housekeeping Task", t, "maintenance_plan")
				for t in maintenance.run(add_days(nowdate(), 40))
			],
		)

	def test_validation(self):
		for bad in (dict(interval_days=0), dict(lead_days=30), dict(lead_days=-1)):
			with self.subTest(bad), self.assertRaises(frappe.ValidationError):
				self.plan(**bad)
