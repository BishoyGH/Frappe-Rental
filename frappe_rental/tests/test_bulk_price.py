"""Bulk price update (F033)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import bulk_price
from frappe_rental.services.setup.setup import create_defaults


class TestBulkPrice(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = ensure_setup_complete()
		create_defaults()
		cls.currency = frappe.db.get_value("Company", company, "default_currency")

	def card(self):
		return frappe.get_doc(
			{
				"doctype": "Rental Rate Card",
				"card_name": f"F033 {random_string(6)}",
				"currency": self.currency,
				"rates": [{"time_unit": "Day", "rate": 100}, {"time_unit": "Hour", "rate": 12}],
			}
		).insert()

	def test_preview_then_apply_in_place(self):
		card = self.card()
		rows = bulk_price.preview(5, rate_cards=[card.name])
		self.assertEqual([(r["old"], r["new"]) for r in rows], [(100, 105), (12, 12.6)])
		card.reload()
		self.assertEqual(card.rates[0].rate, 100)  # preview changes nothing
		self.assertEqual(bulk_price.apply(5, rate_cards=[card.name])["changed"], 2)
		card.reload()
		self.assertEqual([r.rate for r in card.rates], [105, 12.6])

	def test_from_a_date_keeps_old_prices_for_earlier_dates(self):
		card = self.card()
		bulk_price.apply(10, "2027-01-01", [card.name])
		card.reload()
		self.assertEqual(len(card.rates), 4)
		old = [r for r in card.rates if r.rate in (100, 12)]
		new = [r for r in card.rates if r.rate in (110, 13.2)]
		self.assertTrue(all(str(r.valid_to) == "2026-12-31" for r in old))
		self.assertTrue(all(str(r.valid_from) == "2027-01-01" for r in new))

	def test_bad_percent_refused(self):
		for bad in (0, -100, 501):
			with self.assertRaises(frappe.ValidationError):
				bulk_price.preview(bad)
