"""ERPNext Project and Asset sync for long-term rentals (F156)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.contracts import contracts
from frappe_rental.services.operations import project_asset
from frappe_rental.tests import test_allocations as t42
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27
from frappe_rental.tests.test_contracts import make_contract


class TestProjectAsset(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	unit = t42.TestAllocations.unit

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		if not frappe.db.exists("Rental Type", "T156 Asset"):
			frappe.get_doc(
				{
					"doctype": "Rental Type",
					"type_name": "T156 Asset",
					"mode": "Resource",
					"time_unit": "Day",
					"requires_hold": 0,
					"identification_mode": "Asset",
				}
			).insert()

	def asset(self):
		home = f"T156 Home {random_string(4)}"
		frappe.get_doc({"doctype": "Location", "location_name": home}).insert()
		name = f"T156-AST-{random_string(5)}"
		frappe.get_doc(
			{
				"doctype": "Asset",
				"name": name,
				"asset_name": name,
				"company": self.company,
				"location": home,
				"docstatus": 1,
				"status": "Submitted",
				"item_code": t27.t16_item(),
				compat.asset_cost_field(): 12000,
				"value_after_depreciation": 9000,
			}
		).db_insert()
		return name

	def active(self, unit):
		doc = make_contract(allocations=[{"allocation_type": "Specific unit", "rental_unit": unit}])
		contracts.send_for_signature(doc)
		contracts.activate(doc, "Jane")
		doc.reload()
		return doc

	def test_activation_makes_one_project_and_marks_the_asset(self):
		asset = self.asset()
		unit = self.unit("T156 Asset", asset=asset)
		doc = self.active(unit)
		project = frappe.db.get_value("Project", {"rental_contract": doc.name})
		self.assertTrue(project)
		self.assertEqual(frappe.db.get_value("Project", project, "customer"), doc.customer)
		self.assertEqual(
			frappe.db.get_value("Asset", asset, ["rental_customer", "rental_contract"], as_dict=True),
			{"rental_customer": doc.customer, "rental_contract": doc.name},
		)
		self.assertEqual(project_asset.sync(doc)["project"], project)  # twice: still one
		self.assertEqual(frappe.db.count("Project", {"rental_contract": doc.name}), 1)

	def test_units_without_an_asset_are_skipped(self):
		doc = self.active(self.unit())
		self.assertEqual(project_asset.sync(doc)["assets"], [])

	def test_termination_completes_project_and_clears_asset(self):
		asset = self.asset()
		doc = self.active(self.unit("T156 Asset", asset=asset))
		contracts.terminate(doc, "Ended early")
		self.assertEqual(frappe.db.get_value("Project", {"rental_contract": doc.name}, "status"), "Completed")
		self.assertIsNone(frappe.db.get_value("Asset", asset, "rental_contract"))

	def test_economics(self):
		asset = self.asset()
		doc = self.active(self.unit("T156 Asset", asset=asset))
		out = project_asset.economics(doc.name)
		self.assertEqual(out["asset_cost"], 12000)
		self.assertEqual(out["assets"][0]["book_value"], 9000)
		self.assertEqual(out["invoiced"], 0)
		self.assertEqual(out["recovered_percent"], 0)
