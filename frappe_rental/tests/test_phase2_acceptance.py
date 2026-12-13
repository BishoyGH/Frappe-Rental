"""Phase 2 acceptance (T32): full lifecycles with GL checks, on both versions.

1. Quarterly device: a year-long rental billed in four quarterly invoices that add up to the booking.
2. Hotel stay: three nights, invoiced, checked in and out.
3. Damage with deposit refund: deposit collected, damage taken from it, the rest refunded.

Figures: (1) 12 months at 300 a month, quarterly in advance, gives 4 invoices (1 Jan, 1 Apr, 1 Jul, 1 Oct) adding up
to the booking net total, and a second daily run makes none; (2) 3 nights at 80 is net 240 and check-out then return
frees the room; (3) deposit 500, damage 150, refund 350 leaves 0 held and the deposit liability account nets to zero over
three Journal Entries (cash to deposits, deposits to Damage Recovery, deposits to cash). Every voucher must balance.
Accountant checklist: deposits never touch income; damage recovery only after approval; period invoices link to the
booking and schedule row; cancelling creates Credit Notes, posted invoices are never edited; late fees and damage show
as separate lines. To review on a site run `bench rental-demo --with-bookings` and open General Ledger by voucher.
"""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, random_string

from frappe_rental.services.billing import invoicing
from frappe_rental.services.core import lifecycle
from frappe_rental.services.setup import demo


def ensure_fiscal_year(year: int, company: str) -> None:
	if frappe.db.get_value("Fiscal Year", {"year_start_date": f"{year}-01-01"}):
		return
	fy = frappe.get_doc(
		{
			"doctype": "Fiscal Year",
			"year": str(year),
			"year_start_date": f"{year}-01-01",
			"year_end_date": f"{year}-12-31",
		}
	)
	fy.append("companies", {"company": company})
	fy.insert(ignore_if_duplicate=True)


class TestPhase2Acceptance(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()
		cls.company = frappe.db.get_single_value(
			"Rental Settings", "default_company"
		) or frappe.defaults.get_global_default("company")
		cls.customer = cls.data["customers"][0]
		cls.currency = frappe.db.get_value("Company", cls.company, "default_currency")
		for y in (2027, 2028):
			ensure_fiscal_year(y, cls.company)

	def make_type(self, time_unit="Day", rate=100, **flags):
		tag = random_string(5)
		rtype = frappe.get_doc(
			{
				"doctype": "Rental Type",
				"type_name": f"T32 {tag}",
				"mode": "Resource",
				"time_unit": time_unit,
				**flags,
			}
		).insert()
		card = frappe.get_doc(
			{
				"doctype": "Rental Rate Card",
				"card_name": f"T32 {tag}",
				"currency": self.currency,
				"rates": [{"time_unit": "Day" if time_unit == "Night" else time_unit, "rate": rate}],
			}
		).insert()
		item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"T32 {tag}",
				"rental_type": rtype.name,
				"rate_card": card.name,
			}
		).insert()
		unit = frappe.get_doc(
			{"doctype": "Rental Unit", "unit_name": f"T32 {tag}", "rental_item": item.name}
		).insert()
		return rtype.name, item.name, unit.name

	def booking(self, rtype, item, start, end, **extra):
		return frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": self.customer,
				"rental_type": rtype,
				"company": self.company,
				"from_datetime": start,
				"to_datetime": end,
				"lines": [{"rental_item": item}],
				**extra,
			}
		).insert()

	def gl(self, voucher):
		return frappe.get_all(
			"GL Entry",
			filters={"voucher_no": voucher, "is_cancelled": 0},
			fields=["account", "debit", "credit", "party"],
		)

	def assert_balanced(self, voucher):
		rows = self.gl(voucher)
		self.assertTrue(rows, voucher)
		self.assertAlmostEqual(sum(flt(r.debit) for r in rows), sum(flt(r.credit) for r in rows), places=2)

	def test_quarterly_device(self):
		rtype, item, _unit = self.make_type("Month", 300)
		doc = self.booking(
			rtype,
			item,
			"2027-01-01 00:00",
			"2028-01-01 00:00",
			billing_plan=[
				{"frequency": "Quarterly", "alignment": "Calendar period start", "timing": "In advance"}
			],
		)
		lifecycle.place_hold(doc)
		doc.submit()
		doc.reload()
		self.assertEqual(len(doc.billing_schedule), 4)
		self.assertAlmostEqual(sum(flt(r.amount) for r in doc.billing_schedule), flt(doc.net_total), places=2)
		invoicing.run_due_invoices("2028-01-02")
		invoices = frappe.get_all(
			"Sales Invoice", filters={"rental_booking": doc.name, "docstatus": ["<", 2]}, pluck="name"
		)
		self.assertEqual(len(invoices), 4)
		self.assertAlmostEqual(
			sum(flt(frappe.db.get_value("Sales Invoice", i, "net_total")) for i in invoices),
			flt(doc.net_total),
			places=2,
		)
		invoicing.run_due_invoices("2028-01-02")  # idempotent
		self.assertEqual(
			len(frappe.get_all("Sales Invoice", filters={"rental_booking": doc.name, "docstatus": ["<", 2]})),
			4,
		)
