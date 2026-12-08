"""Follow-up batch F321 to F327: guard Timesheets, own rate, week across a month end, Settings options,
cleaning stock, complaint Issue and housekeeping task, incident email, archive with invoices."""

from unittest import mock

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, random_string

from frappe_rental.api import desk_options
from frappe_rental.services.cleaning import cleaning
from frappe_rental.services.core import booking_archive
from frappe_rental.services.guarding import guard_billing, guarding
from frappe_rental.services.operations import report_packs
from frappe_rental.tests import test_spare_parts
from frappe_rental.tests.test_contracts import make_contract
from frappe_rental.tests.test_guard_billing import TODAY, worked
from frappe_rental.tests.test_guarding import guard, post


def employee(company):
	if not frappe.db.exists("Gender", "Female"):
		frappe.get_doc({"doctype": "Gender", "gender": "Female"}).insert()
	return (
		frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": f"G{random_string(5)}",
				"gender": "Female",
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2020-01-01",
				"company": company,
				"status": "Active",
			}
		)
		.insert()
		.name
	)


class TestGuardPay(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for dt in ("Rental Post Billing", "Rental Shift", "Rental Post", "Rental Guard"):
			frappe.db.delete(dt)
		self.contract = make_contract()

	def post(self, **kw):
		values = {"contract": self.contract.name, "rate": 100, "shortfall_credit_percent": 0}
		return post("TG Pay", **{**values, **kw}).name

	def test_finished_shift_writes_one_timesheet_and_hours_replace_the_shift_length(self):
		emp = employee(self.contract.company)
		g = guard("Paid", employee=emp)
		p = self.post(billing_basis="Per hour", rate=10)
		s = guarding.add_shift(p, "2031-03-10", "Day", g)
		start = "2031-03-10 07:00:00"
		frappe.db.set_value(
			"Rental Shift", s, {"status": "Checked in", "check_in": start, "check_out": "2031-03-10 17:00:00"}
		)
		guarding.check_out(s, "2031-03-10 17:00:00")
		ts = frappe.db.get_value("Rental Shift", s, "timesheet")
		self.assertTrue(ts)
		self.assertEqual(guarding.log_hours(s), ts)  # twice: same Timesheet
		self.assertEqual(frappe.db.count("Timesheet", {"employee": emp}), 1)
		sheet = frappe.get_doc("Timesheet", ts)
		self.assertEqual((sheet.docstatus, flt(sheet.total_hours)), (1, 10))
		r = guard_billing.compute(p, "2031-03-10", "2031-03-10", TODAY)
		self.assertEqual(r["base"], 100)  # 10 payroll hours at 10, not the 12 hour shift

	def test_no_employee_no_timesheet(self):
		g = guard("Plain")
		p = self.post()
		s = guarding.add_shift(p, "2031-03-10", "Day", g)
		frappe.db.set_value("Rental Shift", s, {"status": "Checked in", "check_in": "2031-03-10 07:00:00"})
		guarding.check_out(s, "2031-03-10 19:00:00")
		self.assertFalse(frappe.db.get_value("Rental Shift", s, "timesheet"))

	def test_own_rate_replaces_the_post_rate_and_is_shown_on_the_preview(self):
		g, other = guard("Senior", rate=150), guard("Junior")
		p = self.post(night_premium_percent=50)
		worked(p, "2031-03-10", "Day", g)
		worked(p, "2031-03-12", "Night", g)
		worked(p, "2031-03-11", "Day", other)
		r = guard_billing.compute(p, "2031-03-10", "2031-03-12", TODAY)
		self.assertEqual(r["base"], 150 + 150 + 100)
		self.assertEqual(r["net"], 150 + 225 + 100)  # Senior day 150, night 150 + 50%, Junior 100
		self.assertTrue(any("Senior" in line or g in line for line in r["lines"]))

	def test_overtime_inside_one_month_is_unchanged(self):
		p = self.post(billing_basis="Per hour", rate=10, overtime_premium_percent=100)
		g = guard("Week")
		for day in ("2031-04-14", "2031-04-15", "2031-04-16", "2031-04-17", "2031-04-18"):
			worked(p, day, "Day", g)  # 60 hours: 12 above the limit
		self.assertEqual(guard_billing.compute(p, "2031-04-01", "2031-04-30", "2031-05-01")["overtime"], 120)

	def test_split_week_overtime_is_counted_in_the_period_that_goes_over_and_never_twice(self):
		p = self.post(billing_basis="Per hour", rate=10, overtime_premium_percent=100)
		g = guard("Split")
		# Week Mon 2031-04-28 to Sun 2031-05-04 straddles the month end: 4 shifts in April, 2 in May.
		for day in ("2031-04-28", "2031-04-29", "2031-04-30"):
			worked(p, day, "Day", g)
		for day in ("2031-05-01", "2031-05-02", "2031-05-03"):
			worked(p, day, "Day", g)
		april = guard_billing.compute(p, "2031-04-01", "2031-04-30", "2031-06-01")
		may = guard_billing.compute(p, "2031-05-01", "2031-05-31", "2031-06-01")
		self.assertEqual(april["overtime"], 0)  # 36 hours so far
		self.assertEqual(may["overtime"], 240)  # hours 37 to 72: 24 extra at 10 + 100%
		whole = guard_billing.compute(p, "2031-04-28", "2031-05-04", "2031-06-01")
		self.assertEqual(whole["overtime"], april["overtime"] + may["overtime"])
		a = guard_billing.bill(p, "2031-04-01", "2031-04-30", "2031-06-01")
		again = guard_billing.bill(p, "2031-04-01", "2031-04-30", "2031-06-01")
		self.assertTrue(again["repeat"])
		self.assertEqual(a["overtime"], 0)


class TestDeskOptions(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.addCleanup(frappe.db.set_single_value, "Rental Settings", "report_packs_off", "")

	def test_pack_chooser_hides_a_pack_and_core_stays(self):
		self.assertIn("core", report_packs.enabled_packs())
		out = desk_options.save(0, 0, ["guarding", "core"])
		self.assertEqual({p["key"] for p in out["packs"] if not p["on"]}, {"guarding"})
		self.assertNotIn("guarding", report_packs.enabled_packs())
		self.assertIn("core", report_packs.enabled_packs())
		desk_options.save(0, 0, [])
		self.assertEqual(report_packs.turned_off(), set())

	def test_archive_days_saved_and_bad_input_refused(self):
		out = desk_options.save(45, 1, "[]")
		self.assertEqual((out["archive_after_days"], out["archive_with_invoices"]), (45, 1))
		with self.assertRaises(frappe.ValidationError):
			desk_options.save(-1, 0, [])
		with self.assertRaises(frappe.ValidationError):
			desk_options.save(0, 0, ["nope"])
		desk_options.save(0, 0, [])

	def test_needs_permission(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			desk_options.get()


class TestCleaningStock(FrappeTestCase):
	_tax_template = test_spare_parts.TestSparePartsStock.__dict__["_tax_template"]
	make_fixtures = test_spare_parts.TestSparePartsStock.__dict__["make_fixtures"]
	unit = test_spare_parts.TestSparePartsStock.__dict__["unit"]
	part = test_spare_parts.TestSparePartsStock.__dict__["part"]
	on_hand = test_spare_parts.TestSparePartsStock.__dict__["on_hand"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		frappe.db.set_single_value("Rental Settings", "default_company", cls.company)

	def setUp(self):
		frappe.set_user("Administrator")
		for dt in ("Rental Cleaning Visit", "Rental Cleaning Site"):
			frappe.db.delete(dt)
		self.contract = make_contract(company=self.company)

	def site(self, **kw):
		return frappe.get_doc(
			{
				"doctype": "Rental Cleaning Site",
				"site_name": "TS Tower",
				"contract": self.contract.name,
				"frequency": "Daily",
				"rate": 500,
				**kw,
			}
		).insert()

	def test_finished_visit_issues_stock_once_and_prices_from_the_item(self):
		code, warehouse = self.part(qty=10)
		s = self.site(warehouse=warehouse)
		v = cleaning.add_visit(s.name, "2031-03-10")
		out = cleaning.complete(v, 2, uses=[{"item_name": "Soap", "item_code": code, "quantity": 4}])
		self.assertEqual(self.on_hand(code, warehouse), 6)
		self.assertEqual(flt(out["supplies_cost"]), 20)  # 4 at the 5 valuation rate
		visit = frappe.get_doc("Rental Cleaning Visit", v)
		self.assertTrue(visit.stock_entry)
		cleaning.complete(v, 2)  # twice
		self.assertEqual(self.on_hand(code, warehouse), 6)

	def test_stock_item_without_a_warehouse_is_refused(self):
		code, _w = self.part(qty=10)
		v = cleaning.add_visit(self.site().name, "2031-03-10")
		with self.assertRaises(frappe.ValidationError):
			cleaning.complete(v, 1, uses=[{"item_name": "Soap", "item_code": code, "quantity": 1}])

	def test_low_score_opens_one_customer_issue_and_site_unit_gets_a_task(self):
		unit = self.unit()
		s = self.site(rental_unit=unit)
		v = cleaning.add_visit(s.name, "2031-03-10")
		cleaning.complete(v, 1)
		visit = frappe.get_doc("Rental Cleaning Visit", v)
		task = frappe.get_doc("Rental Housekeeping Task", visit.housekeeping_task)
		self.assertEqual((task.rental_unit, task.status), (unit, "Done"))
		cleaning.score(v, 1, "Dirty")
		cleaning.score(v, 2, "Still dirty")
		issue = frappe.db.get_value("Rental Cleaning Visit", v, "issue")
		self.assertTrue(issue)
		self.assertEqual(frappe.db.get_value("Issue", issue, "customer"), s.customer)
		self.assertEqual(frappe.db.count("Issue", {"customer": s.customer}), 1)


class TestIncidentEmail(FrappeTestCase):
	def test_share_emails_the_client_once(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Incident")
		customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": f"TI {random_string(5)}",
				"customer_type": "Individual",
				"email_id": "client@example.com",
			}
		).insert()
		p = post("TI Post", customer=customer.name)
		inc = guarding.report_incident(p.name, "Gate forced", "High")
		with mock.patch("frappe_rental.services.setup.rtl.mail") as mail:
			out = guarding.share_with_client(inc)
			guarding.share_with_client(inc)
		self.assertTrue(out["emailed"])
		self.assertEqual(mail.call_count, 1)
		self.assertEqual(mail.call_args[0][0], ["client@example.com"])

	def test_no_email_address_still_shares(self):
		frappe.set_user("Administrator")
		customer = frappe.get_doc(
			{"doctype": "Customer", "customer_name": f"TJ {random_string(5)}", "customer_type": "Individual"}
		).insert()
		p = post("TJ Post", customer=customer.name)
		inc = guarding.report_incident(p.name, "Fence cut", "Low")
		self.assertFalse(guarding.share_with_client(inc)["emailed"])
		self.assertEqual(frappe.db.get_value("Rental Incident", inc, "client_notified"), 1)


class TestArchiveInvoices(FrappeTestCase):
	def test_settled_invoices_are_kept_in_place_only_when_the_setting_is_on(self):
		with (
			mock.patch.object(
				booking_archive, "link_fields", return_value=[("Sales Invoice", "rental_booking")]
			),
			mock.patch.object(booking_archive.frappe.db, "exists", return_value=True),
			mock.patch.object(booking_archive, "_settled", return_value=True),
			mock.patch.object(booking_archive.frappe, "get_all", return_value=["SINV-1"]),
		):
			with mock.patch.object(booking_archive, "with_invoices_on", return_value=False):
				self.assertEqual(booking_archive.kept_records("B1"), {})
			with mock.patch.object(booking_archive, "with_invoices_on", return_value=True):
				self.assertEqual(booking_archive.kept_records("B1"), {"Sales Invoice": ["SINV-1"]})
			with mock.patch.object(booking_archive, "with_invoices_on", return_value=True):
				self.assertEqual(booking_archive.dependents("B1"), ({}, []))
			with mock.patch.object(booking_archive, "with_invoices_on", return_value=False):
				self.assertEqual(booking_archive.dependents("B1"), ({}, ["Sales Invoice"]))

	def test_unpaid_invoice_blocks(self):
		with (
			mock.patch.object(booking_archive, "_settled", return_value=False),
			mock.patch.object(booking_archive, "with_invoices_on", return_value=True),
			mock.patch.object(
				booking_archive, "link_fields", return_value=[("Sales Invoice", "rental_booking")]
			),
			mock.patch.object(booking_archive.frappe.db, "exists", return_value=True),
			mock.patch.object(booking_archive.frappe, "get_all", return_value=["SINV-1"]),
		):
			self.assertEqual(booking_archive.dependents("B1"), ({}, ["Sales Invoice"]))
