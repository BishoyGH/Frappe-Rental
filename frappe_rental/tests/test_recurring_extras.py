"""F050: recurring extras bill as their own schedule lines."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, random_string

from frappe_rental.services.billing import billing_schedule, invoicing
from frappe_rental.tests import test_erpnext_sync as t16

MONTHLY = {"frequency": "Monthly", "alignment": "Calendar period start", "timing": "In advance"}
CLEANING = {"description": "Monthly cleaning", "frequency": "Monthly", "amount": 40}


class TestExtraGenerator(FrappeTestCase):
	def test_monthly_extra_rows_tagged(self):
		from datetime import date

		rows = billing_schedule.generate_extra(CLEANING, date(2026, 1, 1), date(2026, 3, 31))
		self.assertEqual([r["amount"] for r in rows], [40, 40, 40])
		self.assertTrue(all(r["extra_label"] == "Monthly cleaning" for r in rows))
		self.assertEqual(rows[1]["invoice_date"], date(2026, 2, 1))


class TestRecurringExtras(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def booking(self):
		item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"F050 {random_string(6)}",
				"rental_type": "T16 Device",
				"rate_card": "T16 Card",
			}
		).insert()
		unit = frappe.get_doc(
			{"doctype": "Rental Unit", "unit_name": f"F050 {random_string(6)}", "rental_item": item.name}
		).insert()
		doc = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": self.customer,
				"rental_type": "T16 Device",
				"company": self.company,
				"from_datetime": "2026-01-01 00:00",
				"to_datetime": "2026-04-01 00:00",
				"lines": [{"rental_item": item.name, "rental_unit": unit.name, "qty": 1}],
				"billing_plan": [MONTHLY],
				"recurring_extras": [CLEANING],
			}
		).insert()
		doc.submit()
		doc.reload()
		return doc

	def test_extra_rows_do_not_change_main_schedule(self):
		doc = self.booking()
		main = [r for r in doc.billing_schedule if not r.extra_label]
		extra = [r for r in doc.billing_schedule if r.extra_label]
		self.assertEqual(len(main), 3)
		self.assertEqual(len(extra), 3)
		self.assertEqual(flt(sum(r.amount for r in main), 2), flt(doc.net_total, 2))

	def test_extra_invoiced_as_own_line_once(self):
		doc = self.booking()
		invoicing.run_due_invoices("2026-01-15")
		invoicing.run_due_invoices("2026-01-15")
		sis = frappe.get_all(
			"Sales Invoice", filters={"rental_booking": doc.name, "docstatus": 1}, pluck="name"
		)
		self.assertEqual(len(sis), 2)  # main period row and extra row
		descs = [
			d for si in sis for d in frappe.get_all("Sales Invoice Item", {"parent": si}, pluck="description")
		]
		self.assertEqual(sum("Monthly cleaning" in d for d in descs), 1)
