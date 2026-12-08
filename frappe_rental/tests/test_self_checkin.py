"""Customer self check-in (F069)."""

import base64

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import check_in as staff_api
from frappe_rental.api import portal as api
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests import test_portal as t37

PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"x" * 40).decode()


class TestSelfCheckIn(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = ensure_setup_complete()
		create_defaults()
		cur = frappe.db.get_value("Company", company, "default_currency")
		t37.make(
			"Rental Rate Card",
			"card_name",
			"T37 Card",
			currency=cur,
			rates=[{"time_unit": "Hour", "rate": 10}],
		)
		t37.make("Rental Type", "type_name", "T37 Type", mode="Resource", time_unit="Hour", requires_hold=1)

	tearDown = t37.TestPortal.tearDown
	item = t37.TestPortal.item
	customer_booking = t37.TestPortal.customer_booking

	def submit(self, name, **kw):
		args = {
			"id_type": "Passport",
			"id_number": "A1234567",
			"id_file": PNG,
			"signed_by": "Pat Portal",
			"accept": True,
		}
		args.update(kw)
		return api.submit_checkin(name, **args)

	def test_submit_verify_and_resubmit(self):
		_user, name = self.customer_booking(self.item(), "2027-07-01")
		self.assertIsNone(api.checkin_status(name)["check_in"])
		for bad in (
			{"id_file": "data:text/html;base64,AAAA"},
			{"id_type": "Library card"},
			{"accept": False},
			{"signed_by": " "},
		):
			with self.assertRaises(frappe.ValidationError):
				self.submit(name, **bad)
		out = self.submit(name)
		self.assertEqual(out["status"], "Submitted")
		with self.assertRaises(frappe.ValidationError):
			self.submit(name)  # already submitted
		row = frappe.get_doc("Rental Check In", out["check_in"])
		file = frappe.get_doc("File", {"attached_to_name": row.name})
		self.assertTrue(file.is_private)
		self.assertEqual(row.signed_by, "Pat Portal")

		frappe.set_user("Administrator")
		with self.assertRaises(frappe.ValidationError):
			staff_api.decide(row.name, False)  # a rejection needs a reason
		self.assertEqual(staff_api.decide(row.name, False, "Photo is blurry")["status"], "Rejected")
		self.assertEqual(staff_api.decide(row.name, False, "Photo is blurry")["status"], "Rejected")
		self.assertEqual(staff_api.decide(row.name, True)["status"], "Verified")

	def test_other_customer_and_guest_refused(self):
		item = self.item()
		user_a, a = self.customer_booking(item, "2027-07-05")
		user_b, _b = self.customer_booking(item, "2027-07-06")
		with self.assertRaises(frappe.DoesNotExistError):
			self.submit(a)
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			self.submit(a)

	def test_retention_purges_id_after_booking_ends(self):
		from frappe.utils import add_days

		from frappe_rental.services.setup import retention

		_user, name = self.customer_booking(self.item(), "2027-07-09")
		out = self.submit(name)
		frappe.set_user("Administrator")
		self.assertEqual(retention.purge_expired(), 0)  # retention off
		frappe.db.set_single_value("Rental Settings", "id_retention_days", 30)
		try:
			self.assertEqual(retention.purge_expired(add_days("2027-07-09", 5)), 0)  # too soon
			self.assertEqual(retention.purge_expired(add_days("2027-07-09", 60)) >= 1, True)
			row = frappe.get_doc("Rental Check In", out["check_in"])
			self.assertFalse(row.id_number or row.id_document)
			self.assertEqual((row.status, row.signed_by), ("Submitted", "Pat Portal"))
			self.assertFalse(frappe.db.exists("File", {"attached_to_name": row.name}))
			self.assertEqual(retention.purge_expired(add_days("2027-07-09", 60)), 0)  # idempotent
		finally:
			frappe.db.set_single_value("Rental Settings", "id_retention_days", 0)
