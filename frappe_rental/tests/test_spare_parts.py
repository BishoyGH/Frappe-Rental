"""Spare parts and consumables stock link (F221)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, nowdate, random_string

from frappe_rental.services.machines import spare_parts
from frappe_rental.services.operations import housekeeping, maintenance_costs
from frappe_rental.tests import test_allocations as t42
from frappe_rental.tests import test_erpnext_sync as t16


class TestSparePartsStock(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	unit = t42.TestAllocations.unit

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		frappe.db.set_single_value("Rental Settings", "default_company", cls.company)

	def part(self, qty=10, reorder=0):
		code = f"T221-{random_string(5)}"
		warehouse = frappe.db.get_value("Warehouse", {"company": self.company, "is_group": 0})
		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 1,
				"rental_spare_part": 1,
			}
		)
		if reorder:
			item.append(
				"reorder_levels",
				{
					"warehouse": warehouse,
					"warehouse_reorder_level": reorder,
					"warehouse_reorder_qty": 5,
					"material_request_type": "Purchase",
				},
			)
		item.insert()
		if qty:
			se = frappe.new_doc("Stock Entry")
			se.update(
				{
					"stock_entry_type": "Material Receipt",
					"purpose": "Material Receipt",
					"company": self.company,
				}
			)
			se.append("items", {"item_code": code, "qty": qty, "t_warehouse": warehouse, "basic_rate": 5})
			se.insert()
			se.submit()
		return code, warehouse

	def task(self, code, warehouse, qty=3, cost=10):
		return frappe.get_doc(
			{
				"doctype": "Rental Housekeeping Task",
				"rental_unit": self.unit(),
				"task_type": "Maintenance",
				"cost": cost,
				"parts": [{"item_code": code, "qty": qty, "warehouse": warehouse}],
			}
		).insert()

	def on_hand(self, code, warehouse):
		return flt(frappe.db.get_value("Bin", {"item_code": code, "warehouse": warehouse}, "actual_qty"))

	def test_parts_are_issued_when_task_is_done_and_only_once(self):
		code, warehouse = self.part()
		task = self.task(code, warehouse)
		self.assertEqual(self.on_hand(code, warehouse), 10)  # nothing moves before the task is done
		housekeeping.complete(task.name)
		task.reload()
		self.assertEqual(self.on_hand(code, warehouse), 7)
		self.assertEqual(flt(task.parts_cost), 15)  # 3 at the 5 valuation rate
		self.assertTrue(task.parts[0].stock_entry)
		self.assertIsNone(spare_parts.issue_task_parts(task))  # saving again issues nothing
		task.save()
		self.assertEqual(self.on_hand(code, warehouse), 7)

	def test_parts_cost_joins_the_maintenance_cost(self):
		code, warehouse = self.part()
		task = self.task(code, warehouse, qty=2, cost=10)
		housekeeping.complete(task.name)
		rows = maintenance_costs.by_unit(nowdate(), nowdate())
		mine = next(r for r in rows if r["unit"] == task.rental_unit)
		self.assertEqual(mine["cost"], 20)  # 10 labour plus 2 parts at 5

	def test_missing_warehouse_or_non_stock_item_is_refused(self):
		code, _warehouse = self.part()
		task = frappe.get_doc(
			{
				"doctype": "Rental Housekeeping Task",
				"rental_unit": self.unit(),
				"task_type": "Maintenance",
				"parts": [{"item_code": code, "qty": 1}],
			}
		).insert()
		with self.assertRaises(frappe.ValidationError):
			spare_parts.issue_task_parts(task)  # no warehouse and no default
		plain = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": f"T221P-{random_string(4)}",
				"item_name": "Plain",
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert()
		task2 = self.task(
			plain.name, frappe.db.get_value("Warehouse", {"company": self.company, "is_group": 0})
		)
		with self.assertRaises(frappe.ValidationError):
			spare_parts.issue_task_parts(task2)

	def test_low_stock_uses_the_reorder_level(self):
		code, warehouse = self.part(qty=4, reorder=5)
		ok, ok_wh = self.part(qty=20, reorder=5)
		low = {r["item_code"] for r in spare_parts.low_stock()}
		self.assertIn(code, low)
		self.assertNotIn(ok, low)
		never = self.part(qty=0)[0]  # in no warehouse yet
		self.assertIn(never, {r["item_code"] for r in spare_parts.low_stock()})
		self.assertEqual(
			next(r for r in spare_parts.stock_levels(warehouse) if r["item_code"] == code)["qty"], 4
		)
