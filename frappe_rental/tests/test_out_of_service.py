"""Recall and out-of-service flag (F227)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import unit as api
from frappe_rental.services.core import availability, out_of_service
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27


class TestOutOfService(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	book = t27.TestHandover.book

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		frappe.set_user("Administrator")

	def test_flag_blocks_unit_and_comments_on_future_bookings(self):
		booking, unit = self.book("None", start="2031-07-01 10:00", end="2031-07-03 10:00")
		found = api.bookings_needing_unit(unit.name)
		self.assertEqual([b.name for b in found], [booking.name])
		out = api.flag_out_of_service(unit.name, "Recall notice", "2031-06-01 00:00:00")
		self.assertTrue(out["created"])
		self.assertEqual([b.name for b in out["affected"]], [booking.name])
		self.assertEqual(frappe.db.get_value("Rental Unit", unit.name, "status"), "Maintenance")
		comments = frappe.get_all(
			"Comment",
			filters={"reference_doctype": "Rental Booking", "reference_name": booking.name},
			pluck="content",
		)
		self.assertTrue([c for c in comments if "Recall notice" in c])
		self.assertFalse(availability.is_available(unit.name, "2031-08-01 10:00:00", "2031-08-02 10:00:00"))

	def test_flag_twice_reuses_block_and_comments_once(self):
		booking, unit = self.book("None", start="2031-09-01 10:00", end="2031-09-03 10:00")
		first = out_of_service.flag(unit.name, "Breakdown", "2031-08-01 00:00:00")
		second = out_of_service.flag(unit.name, "Breakdown", "2031-08-01 00:00:00")
		self.assertEqual((second["created"], second["block"]), (False, first["block"]))
		comments = frappe.get_all(
			"Comment",
			filters={"reference_doctype": "Rental Booking", "reference_name": booking.name},
			pluck="content",
		)
		self.assertEqual(len([c for c in comments if "Breakdown" in c]), 1)

	def test_clear_puts_unit_back_in_service(self):
		_booking, unit = self.book("None", start="2031-10-01 10:00", end="2031-10-03 10:00")
		self.assertFalse(out_of_service.clear(unit.name))
		out_of_service.flag(unit.name, "Repair")
		self.assertTrue(out_of_service.clear(unit.name))
		self.assertEqual(frappe.db.get_value("Rental Unit", unit.name, "status"), "Available")
		self.assertTrue(availability.is_available(unit.name, "2032-01-01 10:00:00", "2032-01-02 10:00:00"))

	def test_reason_is_required(self):
		_booking, unit = self.book("None", start="2031-11-01 10:00", end="2031-11-03 10:00")
		with self.assertRaises(frappe.ValidationError):
			out_of_service.flag(unit.name, " ")
