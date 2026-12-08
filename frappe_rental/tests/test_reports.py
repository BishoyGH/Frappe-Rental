"""Reports and dashboard (T30): revenue reconciles to the GL; occupancy, overdue, history, ROI."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, nowdate

from frappe_rental.api import dashboard
from frappe_rental.api import statement as statement_api
from frappe_rental.services.billing import erpnext_sync, statement
from frappe_rental.services.operations import reports
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27

REPORTS = (
	"Rental Revenue",
	"Rental Occupancy",
	"Rental Overdue Returns",
	"Rental Unit History",
	"Rental Asset ROI",
	"Rental Availability",
)


class TestReports(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking
	book = t27.TestHandover.book
	handover = t27.TestHandover.handover

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def test_revenue_reconciles_to_gl(self):
		for taxes in (True, False):
			doc = self.booking(taxes=taxes)
			erpnext_sync.make_sales_invoice(doc)
		today = nowdate()
		rows = reports.revenue(today, today, self.company)
		total = flt(sum(flt(r.revenue) for r in rows), 2)
		self.assertGreater(total, 0)
		self.assertEqual(total, flt(reports.revenue_gl_total(today, today, self.company), 2))
		by_location = reports.revenue(today, today, self.company, group_by="location")
		self.assertEqual(flt(sum(flt(r.revenue) for r in by_location), 2), total)

	def test_occupancy(self):
		booking, unit = self.book("None", start="2026-08-01 00:00", end="2026-08-11 00:00")
		rows = {
			r["name"]: r
			for r in reports.occupancy(
				"2026-08-01 00:00", "2026-08-21 00:00", rental_type=booking.rental_type
			)
		}
		self.assertEqual(rows[unit.name]["booked_hours"], 240)
		self.assertEqual(rows[unit.name]["occupancy_pct"], 50)

	def test_overdue_and_history(self):
		booking, unit = self.book("None", start="2026-08-01 00:00", end="2026-08-02 00:00")
		self.handover(booking, "Check-out", "2026-08-01 00:10", unit=unit.name)
		self.assertIn(booking.name, [r.name for r in reports.overdue_returns("2026-08-03 00:00")])
		kinds = [e["kind"] for e in reports.unit_history(unit.name)]
		self.assertIn("Booking", kinds)
		self.assertIn("Check-out", kinds)

	def test_reports_execute(self):
		today = nowdate()
		filters = {
			"Rental Revenue": {"from_date": today, "to_date": today, "group_by": "rental_type"},
			"Rental Occupancy": {"from_date": today, "to_date": add_days(today, 7)},
			"Rental Overdue Returns": {},
			"Rental Unit History": {"rental_unit": frappe.db.get_value("Rental Unit", {})},
			"Rental Asset ROI": {},
			"Rental Availability": {
				"from_datetime": f"{add_days(today, 30)} 10:00",
				"to_datetime": f"{add_days(today, 31)} 10:00",
			},
		}
		from frappe.desk.query_report import run

		for name in REPORTS:
			with self.subTest(report=name):
				self.assertTrue(frappe.db.exists("Report", name))
				result = run(name, filters=filters[name])
				self.assertIn("result", result)

	def test_dashboard_kpis(self):
		data = dashboard.kpis()
		for key in ("units", "active_bookings", "overdue_returns", "revenue_this_month", "deposits_held"):
			self.assertIn(key, data)

	def test_today_board_shape_and_permission(self):
		data = dashboard.today()
		for key in ("arrivals", "departures", "in_house", "overdue"):
			self.assertIsInstance(data[key], list)
		self.assertEqual(reports.today_board(now="2026-01-01 10:00", location="__none__")["arrivals"], [])
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				dashboard.today()
		finally:
			frappe.set_user("Administrator")

	def test_statement_and_payment_reminders(self):
		self.assertEqual(statement.bucket_for(0), "current")
		self.assertEqual(statement.bucket_for(30), "1_30")
		self.assertEqual(statement.bucket_for(45), "31_60")
		self.assertEqual(statement.bucket_for(200), "over_90")
		doc = self.booking(taxes=False)
		invoice = erpnext_sync.make_sales_invoice(doc)
		late = add_days(nowdate(), 200)
		data = statement.statement(doc.customer, late)
		row = next(r for r in data["invoices"] if r.name == invoice)
		self.assertEqual(row["bucket"], "over_90")
		self.assertEqual(
			data["total_outstanding"], flt(sum(flt(r.outstanding_amount) for r in data["invoices"]), 2)
		)
		self.assertEqual(statement.statement(doc.customer, nowdate())["buckets"]["over_90"], 0)
		self.assertGreaterEqual(statement.send_reminders(late), 1)
		self.assertEqual(statement.send_reminders(late), 0)  # idempotent: same stage fires once
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				statement_api.get(doc.customer)
		finally:
			frappe.set_user("Administrator")

	def test_audit_trail(self):
		import json

		from frappe_rental.api import audit as audit_api

		doc = self.booking(taxes=False)
		frappe.get_doc(
			{
				"doctype": "Version",
				"ref_doctype": "Rental Booking",
				"docname": doc.name,
				"data": json.dumps({"changed": [["source", "Web", "=cmd|' /C calc'!A0"]]}),
			}
		).insert(ignore_permissions=True)  # test fixture: a change log row
		rows = audit_api.trail(doctype="Rental Booking", name=doc.name)
		self.assertEqual([(r["field"], r["old"]) for r in rows], [("source", "Web")])
		self.assertEqual(audit_api.trail(name=doc.name, from_date="2999-01-01"), [])
		csv_text = audit_api.export(name=doc.name)
		self.assertIn("'=cmd", csv_text)  # formulas are neutralised
		with self.assertRaises(frappe.ValidationError):
			audit_api.trail(doctype="Customer")
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				audit_api.trail()
		finally:
			frappe.set_user("Administrator")

	def test_report_builder(self):
		from frappe_rental.api import report_builder as rb

		doc = self.booking(taxes=False)
		self.assertIn("Rental Booking", [s["doctype"] for s in rb.sources()])
		plain = rb.run(
			"Rental Booking",
			columns=["name", "status", "grand_total"],
			filters=[{"field": "name", "value": doc.name}],
		)
		self.assertEqual([r["name"] for r in plain["rows"]], [doc.name])
		grouped = rb.run("Rental Booking", group_by="status", measures=["grand_total"])
		everything = rb.run("Rental Booking", columns=["name", "grand_total"])
		self.assertEqual(sum(g["count"] for g in grouped["rows"]), len(everything["rows"]))
		self.assertAlmostEqual(
			sum(g["grand_total"] for g in grouped["rows"]),
			sum(flt(r["grand_total"]) for r in everything["rows"]),
			places=1,
		)
		monthly = rb.run("Rental Booking", group_by="from_datetime", period="month")
		self.assertTrue(all(len(r["from_datetime"]) in (0, 7) for r in monthly["rows"]))
		text = rb.export(
			"Rental Booking",
			columns='["name", "status"]',
			filters=f'[{{"field": "name", "value": "{doc.name}"}}]',
		)
		self.assertIn(doc.name, text)
		for bad in (
			dict(doctype="User"),
			dict(doctype="Rental Booking", columns=["owner"]),
			dict(doctype="Rental Booking", group_by="owner"),
			dict(doctype="Rental Booking", filters=[{"field": "name", "op": "; drop", "value": "x"}]),
			dict(doctype="Rental Booking", filters=[{"field": "password", "value": "x"}]),
			dict(doctype="Rental Booking", period="year", group_by="status"),
		):
			with self.subTest(bad), self.assertRaises(frappe.ValidationError):
				rb.run(**bad)
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				rb.run("Rental Booking")
		finally:
			frappe.set_user("Administrator")

	def test_customer_360(self):
		from frappe_rental.api import customer as customer_api

		doc = self.booking(taxes=False)
		erpnext_sync.make_sales_invoice(doc)
		data = customer_api.overview(doc.customer)
		self.assertEqual(data["customer"]["name"], doc.customer)
		self.assertIn(doc.name, [b.name for b in data["bookings"]])
		self.assertGreaterEqual(data["summary"]["bookings"], 1)
		self.assertGreater(data["summary"]["outstanding"], 0)
		self.assertEqual(data["statement"]["customer"], doc.customer)
		with self.assertRaises(frappe.DoesNotExistError):
			customer_api.overview("No Such Customer 360")
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				customer_api.overview(doc.customer)
		finally:
			frappe.set_user("Administrator")

	def test_global_search_and_invoice_preview(self):
		from frappe_rental.api import ops

		doc = self.booking(taxes=False)
		self.assertEqual(ops.search("x"), [])  # too short
		hits = ops.search(doc.name)
		self.assertIn(("Rental Booking", doc.name), {(h["doctype"], h["name"]) for h in hits})
		self.assertTrue(all(h["route"].startswith("/") for h in hits))
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				ops.search(doc.name)
			with self.assertRaises(frappe.PermissionError):
				ops.invoice_preview()
		finally:
			frappe.set_user("Administrator")
		self.assertIsInstance(ops.invoice_preview(add_days(nowdate(), 400)), list)
