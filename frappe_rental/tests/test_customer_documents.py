"""Customer document upload and verification queue (F070)."""

import base64

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.api import customer_documents as api
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import customer_documents as svc
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests import test_portal as t37

PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"x" * 40).decode()


class TestCustomerDocuments(FrappeTestCase):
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

	def test_upload_verify_replace_and_privacy(self):
		self.customer_booking(self.item(), "2027-08-01")
		for bad in (
			{"document_type": "Library card", "file_data": PNG},
			{"document_type": "Passport", "file_data": "data:text/html;base64,AAAA"},
			{"document_type": "Passport", "file_data": PNG, "expires_on": add_days(nowdate(), -1)},
		):
			with self.assertRaises(frappe.ValidationError):
				api.upload_document(**bad)
		first = api.upload_document("Passport", PNG, add_days(nowdate(), 400))
		self.assertTrue(frappe.get_doc("File", {"attached_to_name": first["name"]}).is_private)
		second = api.upload_document("Passport", PNG)  # replaces the unverified one
		self.assertEqual([r["name"] for r in api.mine()], [second["name"]])
		user = frappe.session.user

		frappe.set_user("Administrator")
		self.assertTrue(any(r["name"] == second["name"] for r in api.verification_queue()))
		with self.assertRaises(frappe.ValidationError):
			api.verify_document(second["name"], False)
		self.assertEqual(api.verify_document(second["name"], False, "Blurry")["status"], "Rejected")
		self.assertEqual(api.verify_document(second["name"], True)["status"], "Verified")
		self.assertEqual(api.verify_document(second["name"], True)["status"], "Verified")
		frappe.db.set_value(svc.DOCTYPE, second["name"], "expires_on", add_days(nowdate(), 10))
		self.assertIn(second["name"], [r["name"] for r in svc.expiring(30)])

		frappe.set_user(user)
		third = api.upload_document("Passport", PNG)  # verified one stays, new one is pending
		self.assertEqual({r["name"] for r in api.mine()}, {second["name"], third["name"]})
		with self.assertRaises(frappe.PermissionError):
			api.verification_queue()

	def test_customers_do_not_see_each_others_documents(self):
		item = self.item()
		self.customer_booking(item, "2027-08-02")
		api.upload_document("Driving licence", PNG)
		self.customer_booking(item, "2027-08-03")
		self.assertEqual(api.mine(), [])
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.mine()
		with self.assertRaises(frappe.PermissionError):
			api.upload_document("Passport", PNG)
