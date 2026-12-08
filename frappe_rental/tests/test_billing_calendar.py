"""Billing calendar (F048)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.api import statement as api
from frappe_rental.services.billing import billing_calendar
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_invoicing as t23
from frappe_rental.tests.test_staff_app import make_user

T23 = t23.TestInvoicing.__dict__


class TestBillingCalendar(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	monthly_booking = T23["monthly_booking"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_days_and_totals(self):
		doc = self.monthly_booking()
		rows = [r for r in doc.billing_schedule if r.status == "Planned"]
		self.assertTrue(rows)
		first, last = min(r.invoice_date for r in rows), max(r.invoice_date for r in rows)
		out = api.upcoming(str(first), str(last), doc.customer)
		expected = sum(flt(r.amount) for r in rows)
		self.assertEqual(flt(out["total"], 2), flt(expected, 2))
		self.assertEqual(sum(len(d["invoices"]) for d in out["days"]), len(rows))
		self.assertEqual({i["booking"] for d in out["days"] for i in d["invoices"]}, {doc.name})
		self.assertEqual(api.upcoming(str(first), str(last), "No such customer")["days"], [])

	def test_range_and_permission(self):
		with self.assertRaises(frappe.ValidationError):
			billing_calendar.calendar("2027-02-01", "2027-01-01")
		with self.assertRaises(frappe.ValidationError):
			billing_calendar.calendar("2020-01-01", "2023-01-01")
		frappe.set_user(make_user())
		with self.assertRaises(frappe.PermissionError):
			api.upcoming()
