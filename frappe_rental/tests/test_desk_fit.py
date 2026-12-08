"""Desk fit (A020-A022): native report, cards, chart, buttons and print formats."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.rental.report.rental_report_pack import rental_report_pack
from frappe_rental.services.operations import desk_cards, report_packs
from frappe_rental.services.setup import print_layouts


class TestDeskFit(FrappeTestCase):
	def test_sync_creates_cards_and_chart_once(self):
		desk_cards.sync()
		self.assertEqual(desk_cards.sync(), [])
		first = next(iter(report_packs.KPIS.values()))
		card = frappe.get_doc("Number Card", desk_cards.PREFIX + first["label"])
		self.assertEqual(card.type, "Custom")
		out = desk_cards.card_value(card.filters_json)
		self.assertIn("value", out)
		self.assertTrue(frappe.db.exists("Dashboard Chart", desk_cards.PREFIX + "Revenue by type"))

	def test_unknown_card_key_is_zero(self):
		self.assertEqual(desk_cards.card_value({"key": "nope"})["value"], 0)

	def test_report_pack_script_report(self):
		self.assertTrue(frappe.db.exists("Report", "Rental Report Pack"))
		opts = rental_report_pack.report_options()
		if opts:
			columns, rows = rental_report_pack.execute({"report_key": opts[0]["value"]})
			self.assertTrue(columns)
		with self.assertRaises(frappe.ValidationError):
			rental_report_pack.execute({})

	def test_invoice_and_receipt_formats(self):
		print_layouts.install()
		self.assertEqual(frappe.db.get_value("Print Format", "Rental Invoice", "doc_type"), "Sales Invoice")
		self.assertEqual(frappe.db.get_value("Print Format", "Rental Receipt", "doc_type"), "Payment Entry")
