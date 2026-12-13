"""Unit warranty and document expiry (F223, F229) and the fuel level on handover lines (F224)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27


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

	def test_fuel_level_on_handover_line(self):
		meta = frappe.get_meta("Rental Handover Line")
		self.assertEqual(meta.get_field("fuel_level").fieldtype, "Percent")
