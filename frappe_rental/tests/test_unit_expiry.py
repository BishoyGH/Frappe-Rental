"""Unit warranty and document expiry (F223, F229) and the fuel level on handover lines (F224)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.api import unit as api
from frappe_rental.services.core import staff_alerts, unit_expiry
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27
from frappe_rental.tests.test_staff_alerts import staff_user, unread


class TestUnitExpiry(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	book = t27.TestHandover.book
	handover = t27.TestHandover.handover

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		frappe.set_user("Administrator")

	def test_due_lists_window_and_check_fires_once_and_alerts(self):
		frappe.db.delete("Rental Alert Rule")
		manager = staff_user("Rental Manager")
		_booking, unit = self.book("None")
		frappe.db.set_value(
			"Rental Unit",
			unit.name,
			{
				"warranty_expiry": add_days(nowdate(), 10),
				"insurance_expiry": add_days(nowdate(), 200),
				"registration_expiry": add_days(nowdate(), -3),
			},
		)
		mine = {r["document"] for r in unit_expiry.due() if r["unit"] == unit.name}
		self.assertEqual(mine, {"warranty_expiry", "registration_expiry"})
		self.assertGreaterEqual(unit_expiry.check(), 2)
		self.assertEqual(unit_expiry.check(), 0)
		self.assertEqual(len(unread(manager, unit.name)), 2)
		self.assertIn("Rental Unit", staff_alerts.REFERENCES)
		listed = {r["document"] for r in api.expiring_documents(30) if r["unit"] == unit.name}
		self.assertEqual(listed, mine)
		frappe.db.set_value("Rental Unit", unit.name, "status", "Retired")
		self.assertFalse([r for r in unit_expiry.due() if r["unit"] == unit.name])

	def test_fuel_level_on_handover_line(self):
		meta = frappe.get_meta("Rental Handover Line")
		self.assertEqual(meta.get_field("fuel_level").fieldtype, "Percent")
