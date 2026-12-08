"""Billing holiday (F045)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.billing import billing_holiday
from frappe_rental.services.setup import demo


class TestBillingHoliday(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def booking_with_rows(self, month):
		name = demo.book(
			self.data["customers"][0],
			"Device",
			self.data["items"]["Device"],
			f"2030-{month}-02 10:00",
			f"2030-{month}-04 10:00",
		)
		for day in ("05", "15", "25"):
			frappe.get_doc(
				{
					"doctype": "Rental Billing Schedule",
					"parenttype": "Rental Booking",
					"parentfield": "billing_schedule",
					"parent": name,
					"period_from": f"2030-{month}-01",
					"period_to": f"2030-{month}-28",
					"invoice_date": f"2030-{month}-{day}",
					"amount": 10,
					"status": "Planned",
				}
			).insert(ignore_permissions=True)  # test fixture rows
		return name

	def statuses(self, name):
		return frappe.get_all(
			"Rental Billing Schedule",
			filters={"parent": name, "parenttype": "Rental Booking"},
			fields=["invoice_date", "status"],
			order_by="invoice_date",
		)

	def test_pause_then_resume(self):
		name = self.booking_with_rows("09")
		self.assertEqual(billing_holiday.pause(name, "2030-09-10", "2030-09-30"), {"paused": 2})
		self.assertEqual(
			billing_holiday.pause(name, "2030-09-10", "2030-09-30"), {"paused": 0}
		)  # twice is safe
		rows = {
			str(r.invoice_date): r.status for r in self.statuses(name) if str(r.invoice_date)[:7] == "2030-09"
		}
		self.assertEqual(rows["2030-09-05"], "Planned")
		self.assertEqual(rows["2030-09-15"], "Skipped")
		self.assertEqual(billing_holiday.resume(name), {"resumed": 2})
		again = {
			str(r.invoice_date): r.status for r in self.statuses(name) if str(r.invoice_date)[:7] == "2030-09"
		}
		self.assertEqual(set(again.values()), {"Planned"})

	def test_bad_range_refused(self):
		name = self.booking_with_rows("10")
		with self.assertRaises(frappe.ValidationError):
			billing_holiday.pause(name, "2030-10-20", "2030-10-10")
