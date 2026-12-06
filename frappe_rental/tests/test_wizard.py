"""Guided setup wizard (F211)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import setup as api
from frappe_rental.compat.erpnext import ensure_setup_complete


class TestWizard(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_setup_complete()

	def test_options_and_plan(self):
		keys = {o["key"] for o in api.wizard_options()}
		self.assertEqual(keys, {"equipment", "property", "vehicles", "services", "hotel", "cars", "studio"})
		plan = api.wizard_plan("property")
		self.assertIn("Hotel Room", [p["rental_type"] for p in plan])
		with self.assertRaises(frappe.ValidationError):
			api.wizard_plan("spaceships")

	def test_apply_is_idempotent_and_creates_units_only_where_safe(self):
		first = api.wizard_apply("property", "Wizard Test Site")
		self.assertIn(
			"Sample double room", [frappe.db.get_value("Rental Item", i, "item_name") for i in first["items"]]
		)
		self.assertGreaterEqual(len(first["units"]), 2)
		item = frappe.db.get_value("Rental Item", {"item_name": "Sample double room"})
		self.assertEqual(frappe.db.count("Rental Unit", {"rental_item": item}), 2)
		second = api.wizard_apply("property", "Wizard Test Site")
		self.assertEqual((second["items"], second["units"], second["rate_cards"]), ([], [], []))
		equipment = api.wizard_apply("equipment", "Wizard Test Site")
		serial_item = frappe.db.get_value("Rental Item", {"item_name": "Sample camera kit"})
		self.assertTrue(serial_item)  # the item exists
		self.assertEqual(
			frappe.db.count("Rental Unit", {"rental_item": serial_item}), 0
		)  # serial units are manual
		self.assertTrue(all(p["item_exists"] for p in api.wizard_plan("equipment")))
		self.assertEqual(equipment["units"], [])

	def test_types_only_and_permissions(self):
		self.assertEqual(api.wizard_apply("services", None, 0)["items"], [])
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.wizard_options()
		finally:
			frappe.set_user("Administrator")
