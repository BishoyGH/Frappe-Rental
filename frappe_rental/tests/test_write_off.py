"""Write-off wizard for small balances (F052)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.billing import erpnext_sync, write_off
from frappe_rental.tests import test_erpnext_sync as t16


class TestWriteOff(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		frappe.db.set_single_value("Rental Settings", "write_off_limit", 5)
		cls.cash = frappe.get_cached_value("Company", cls.company, "default_cash_account")

	def invoice_with_balance(self, balance):
		doc = self.booking(taxes=False)
		name = erpnext_sync.make_sales_invoice(doc)
		total = flt(frappe.db.get_value("Sales Invoice", name, "grand_total"))
		compat.make_invoice_payment(name, total - balance, self.cash, "F052")
		return name

	def test_small_balance_is_cleared_once(self):
		name = self.invoice_with_balance(3)
		self.assertIn(name, [r["name"] for r in write_off.candidates()])
		out = write_off.write_off([name])
		self.assertEqual((out["total"], out["skipped"]), (3, []))
		self.assertEqual(flt(frappe.db.get_value("Sales Invoice", name, "outstanding_amount")), 0)
		je = frappe.get_doc("Journal Entry", out["written_off"][0]["journal_entry"])
		self.assertEqual(je.docstatus, 1)
		self.assertEqual(flt(je.total_debit), flt(je.total_credit))
		# A second run skips it and posts nothing more.
		again = write_off.write_off([name])
		self.assertEqual((again["written_off"], again["skipped"]), ([], [name]))

	def test_balance_above_limit_is_not_written_off(self):
		name = self.invoice_with_balance(50)
		self.assertNotIn(name, [r["name"] for r in write_off.candidates()])
		self.assertEqual(write_off.write_off([name])["skipped"], [name])
		self.assertEqual(flt(frappe.db.get_value("Sales Invoice", name, "outstanding_amount")), 50)
		# A caller cannot raise the limit above the setting.
		self.assertEqual(
			write_off.limit(1000), flt(frappe.db.get_single_value("Rental Settings", "write_off_limit"))
		)

	def test_over_limit_balance_needs_approved_request_once(self):
		from frappe_rental.services.contracts import approvals

		frappe.db.delete("Rental Approval Request")
		name = self.invoice_with_balance(50)
		approvals.request("Write-off", 50, "Customer bankrupt", "Sales Invoice", name)
		self.assertEqual(write_off.write_off([name])["skipped"], [name])  # still pending
		request = frappe.db.get_value("Rental Approval Request", {"reference_name": name}, "name")
		approvals.decide(request, True, "ok")
		self.assertIn(name, [r["name"] for r in write_off.candidates()])
		out = write_off.write_off([name])
		self.assertEqual((out["total"], out["skipped"]), (50, []))
		self.assertEqual(frappe.db.get_value("Rental Approval Request", request, "status"), "Used")
		self.assertEqual(flt(frappe.db.get_value("Sales Invoice", name, "outstanding_amount")), 0)

	def test_needs_staff_role(self):
		user = "writeoff-guest@example.com"
		if not frappe.db.exists("User", user):
			frappe.get_doc(
				{"doctype": "User", "email": user, "first_name": "W", "send_welcome_email": 0}
			).insert()
		frappe.set_user(user)
		try:
			with self.assertRaises(frappe.PermissionError):
				write_off.candidates()
		finally:
			frappe.set_user("Administrator")
