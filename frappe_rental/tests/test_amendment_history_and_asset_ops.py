"""Amendment history, auto-assign, depreciation, anomalies, ID masking, maintenance cost (F006, F016, F171, F220, F222, F246)."""

import frappe
from frappe.tests.utils import FrappeTestCase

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
