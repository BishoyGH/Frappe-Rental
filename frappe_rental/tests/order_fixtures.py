"""Fixtures for Rental Order tests (R4), built in code. `OrderCase` gives each test class a company, a customer
and a helper to make a type, rate card, item, unit and order."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.setup import custom_fields
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests.utils import make_customer


class OrderCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = ensure_setup_complete()
		create_defaults()
		custom_fields.install()
		cls.currency = frappe.db.get_value("Company", cls.company, "default_currency")
		cls.customer = make_customer()
		cls.ensure_fiscal_year(2031)

	@classmethod
	def ensure_fiscal_year(cls, year: int) -> None:
		"""Invoices dated in the future need a fiscal year that covers them."""
		name = str(year)
		if not frappe.db.exists("Fiscal Year", name):
			frappe.get_doc(
				{
					"doctype": "Fiscal Year",
					"year": name,
					"year_start_date": f"{year}-01-01",
					"year_end_date": f"{year}-12-31",
				}
			).insert()
		if not frappe.db.exists("Fiscal Year Company", {"parent": name, "company": cls.company}):
			doc = frappe.get_doc("Fiscal Year", name)
			doc.append("companies", {"company": cls.company})
			doc.save()

	def make_type(self, **kw) -> str:
		values = {"mode": "Resource", "time_unit": "Day", "requires_hold": 0, **kw}
		values["type_name"] = values.get("type_name") or f"T-{random_string(6)}"
		frappe.get_doc({"doctype": "Rental Type", **values}).insert()
		return values["type_name"]

	def make_card(self, rates=None, **kw) -> str:
		name = f"Card-{random_string(6)}"
		frappe.get_doc(
			{
				"doctype": "Rental Rate Card",
				"card_name": name,
				"currency": self.currency,
				"rates": rates or [{"time_unit": "Day", "rate": 100}],
				**kw,
			}
		).insert()
		return name

	def make_item(self, rtype: str, card: str | None = None, units: int = 1):
		item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"Item {random_string(6)}",
				"rental_type": rtype,
				"rate_card": card,
			}
		).insert()
		made = [
			frappe.get_doc(
				{
					"doctype": "Rental Unit",
					"unit_name": f"Unit {random_string(6)}",
					"rental_item": item.name,
					**({"serial_no": None}),
				}
			)
			.insert()
			.name
			for _ in range(units)
		]
		return item.name, made

	def make_order(self, rtype: str, start, end=None, lines=None, **kw):
		values = {
			"doctype": "Rental Order",
			"customer": self.customer,
			"rental_type": rtype,
			"company": self.company,
			"start_datetime": start,
			"end_datetime": end,
			"open_ended": 0 if end else 1,
			"lines": lines or [],
			**kw,
		}
		return frappe.get_doc(values).insert()

	def pay(self, sales_invoice: str) -> str:
		from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

		pe = get_payment_entry("Sales Invoice", sales_invoice)
		pe.reference_no, pe.reference_date = "R4", pe.posting_date
		pe.insert()
		pe.submit()
		return pe.name
