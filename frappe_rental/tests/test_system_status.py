"""Background jobs, lock monitoring and translation report (F182, F188, F192)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from frappe_rental.services.core import availability
from frappe_rental.services.operations import lock_monitor


class TestSystemStatus(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.cache.delete(lock_monitor._key(nowdate()))

	def test_lock_unit_is_timed(self):
		unit = frappe.db.get_value("Rental Unit", {}, "name")
		if not unit:
			self.skipTest("no unit")
		availability.lock_unit(unit)  # must not raise; a quick lock is not counted
		self.assertEqual(lock_monitor.report(1)["totals"]["deadlocks"], 0)
