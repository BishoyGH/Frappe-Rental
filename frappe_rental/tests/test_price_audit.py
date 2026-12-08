"""Price change audit log and rollback (F038)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.billing import price_audit
from frappe_rental.services.core import bulk_price
from frappe_rental.services.setup.setup import create_defaults


class TestPriceAudit(FrappeTestCase):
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
				"card_name": f"F038 {random_string(6)}",
				"currency": self.currency,
				"rates": [{"time_unit": "Day", "rate": 100}],
			}
		).insert()

	def test_history_lists_change_and_rollback_restores(self):
		card = self.card()
		self.assertEqual(price_audit.history(card.name), [])  # creating logs nothing
		bulk_price.apply(10, rate_cards=[card.name])
		hist = price_audit.history(card.name)
		self.assertEqual(len(hist), 1)
		self.assertEqual(
			(hist[0].field, float(hist[0].old_value), float(hist[0].new_value)), ("rate", 100, 110)
		)
		self.assertEqual(price_audit.rollback(card.name, hist[0].name)["restored"], 1)
		card.reload()
		self.assertEqual(card.rates[0].rate, 100)
		# The rollback is itself logged, and running it again changes nothing.
		self.assertEqual(len(price_audit.history(card.name)), 2)
		self.assertEqual(price_audit.rollback(card.name, hist[0].name)["restored"], 0)
		card.reload()
		self.assertEqual(card.rates[0].rate, 100)

	def test_unknown_change_refused(self):
		card = self.card()
		with self.assertRaises(frappe.ValidationError):
			price_audit.rollback(card.name, "nope")
