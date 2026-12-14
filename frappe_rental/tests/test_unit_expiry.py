"""Unit warranty and document expiry (F223, F229)."""

import frappe
from frappe.utils import add_days, getdate

from frappe_rental.services.core import unit_expiry
from frappe_rental.tests.order_fixtures import OrderCase


class TestUnitExpiry(OrderCase):
	def test_expiring_documents_fire_once_per_date(self):
		rtype = self.make_type()
		_, units = self.make_item(rtype, self.make_card())
		unit = frappe.get_doc("Rental Unit", units[0])
		unit.insurance_expiry = add_days(getdate(), 10)
		unit.warranty_expiry = add_days(getdate(), 400)  # far away: not due
		unit.save()
		rows = [r for r in unit_expiry.due() if r["unit"] == unit.name]
		self.assertEqual([r["document"] for r in rows], ["insurance_expiry"])
		before = unit_expiry.check()
		self.assertGreaterEqual(before, 1)
		self.assertEqual(unit_expiry.check(), 0)  # the same date does not fire again
		unit.insurance_expiry = add_days(getdate(), 11)
		unit.save()
		self.assertGreaterEqual(unit_expiry.check(), 1)  # a new date does
