"""Portal issue reports with photo (F086)."""

import base64

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import issues as api
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.operations import issues as svc
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests import test_portal as t37
from frappe_rental.tests.test_staff_alerts import staff_user, unread

PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"x" * 40).decode()


class TestIssues(FrappeTestCase):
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

	def test_report_alert_and_resolve(self):
		frappe.db.delete("Rental Alert Rule")
		manager = staff_user("Rental Manager")
		user, name = self.customer_booking(self.item(), "2027-09-01", confirm=True)
		for bad in (
			{"description": "no"},
			{"description": "The tap leaks", "photo": "data:text/html;base64,AAAA"},
		):
			with self.assertRaises(frappe.ValidationError):
				api.report_issue(name, **bad)
		out = api.report_issue(name, "The tap leaks badly", PNG)
		self.assertTrue(frappe.get_doc("File", {"attached_to_name": out["name"]}).is_private)
		self.assertEqual([r["name"] for r in api.my_issues(name)], [out["name"]])

		frappe.set_user("Administrator")
		self.assertTrue(unread(manager, out["name"]))
		self.assertIn(out["name"], [r["name"] for r in api.issue_list()])
		self.assertEqual(api.resolve_issue(out["name"], "Plumber sent")["status"], "Resolved")
		self.assertEqual(api.resolve_issue(out["name"], "again")["status"], "Resolved")
		self.assertEqual(frappe.db.get_value("Issue", out["name"], "resolution_details"), "Plumber sent")
		self.assertNotIn(out["name"], [r["name"] for r in api.issue_list()])

	def test_only_own_active_booking_and_not_guests(self):
		item = self.item()
		_u, held = self.customer_booking(item, "2027-09-02")  # still a hold: not reportable
		with self.assertRaises(frappe.ValidationError):
			api.report_issue(held, "The tap leaks badly")
		_u2, mine = self.customer_booking(item, "2027-09-03", confirm=True)
		with self.assertRaises(frappe.DoesNotExistError):
			api.report_issue(held, "The tap leaks badly")
		for i in range(svc.MAX_OPEN):
			api.report_issue(mine, f"Problem number {i}")
		with self.assertRaises(frappe.ValidationError):
			api.report_issue(mine, "One problem too many")
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.report_issue(mine, "The tap leaks badly")
		with self.assertRaises(frappe.PermissionError):
			api.issue_list()
