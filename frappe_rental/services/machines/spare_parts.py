"""Spare parts and consumables linked to ERPNext stock (F221).

An ERPNext Item flagged ``rental_spare_part`` is a part or consumable of the rental business (filters, bulbs, cleaning
supplies, brake pads). Two things connect it to stock:

* A Housekeeping or maintenance task lists the parts it used. When the task is Done, ``issue_task_parts`` issues them
  from the warehouse through one Material Issue Stock Entry (once, however often the task is saved), prices them at
  the item's valuation rate and records the total on the task as ``parts_cost``, which the maintenance cost reports add
  to the task's own cost.
* ``stock_levels`` and ``low_stock`` show what is on hand per part and warehouse, and which parts are at or below
  their ERPNext reorder level (Item Reorder), so purchasing happens before the shelf is empty.

Parts used on a customer visit (billable) are a different flow: see ``visit_parts``.
"""

import frappe
from frappe import _
from frappe.utils import flt

TASK = "Rental Housekeeping Task"


def _warehouse(item_code: str, company: str) -> str | None:
	return frappe.db.get_value("Item Default", {"parent": item_code, "company": company}, "default_warehouse")


def _company(task) -> str | None:
	return frappe.db.get_single_value(
		"Rental Settings", "default_company"
	) or frappe.defaults.get_user_default("Company")


def valuation_rate(item_code: str, warehouse: str | None) -> float:
	rate = 0.0
	if warehouse:
		rate = flt(
			frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "valuation_rate")
		)
	return (
		rate
		or flt(frappe.db.get_value("Item", item_code, "valuation_rate"))
		or flt(frappe.db.get_value("Item", item_code, "standard_rate"))
	)


def issue_task_parts(task) -> str | None:
	"""Issue the task's parts that are not issued yet. Returns the Stock Entry name, or None when there was nothing to do."""
	rows = [r for r in (task.get("parts") or []) if not r.stock_entry and flt(r.qty) > 0]
	if not rows:
		return None
	company = _company(task)
	frappe.db.get_value(TASK, task.name, "name", for_update=True)  # one issuer at a time
	items, rates = [], {}
	for row in rows:
		if not frappe.db.get_value("Item", row.item_code, "is_stock_item"):
			frappe.throw(_("{0} is not a stock item").format(row.item_code))
		warehouse = row.warehouse or _warehouse(row.item_code, company)
		if not warehouse:
			frappe.throw(_("Choose the warehouse for {0}").format(row.item_code))
		rates[row.name] = (warehouse, valuation_rate(row.item_code, warehouse))
		items.append({"item_code": row.item_code, "qty": flt(row.qty), "s_warehouse": warehouse})
	entry = frappe.get_doc(
		{
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Issue",
			"purpose": "Material Issue",
			"company": company,
			"remarks": _("Parts used on {0} ({1})").format(task.name, task.rental_unit),
			"items": items,
		}
	)
	entry.flags.ignore_permissions = True  # issued when a permission-checked task is closed
	entry.insert()
	entry.submit()
	total = 0.0
	for row in rows:
		warehouse, rate = rates[row.name]
		cost = flt(rate * flt(row.qty), 2)
		total += cost
		frappe.db.set_value(
			"Rental Task Part",
			row.name,
			{"stock_entry": entry.name, "warehouse": warehouse, "cost": cost},
			update_modified=False,
		)
	task.db_set("parts_cost", flt(flt(task.get("parts_cost")) + total, 2), update_modified=False)
	return entry.name


def on_task_done(task) -> None:
	if task.status == "Done":
		issue_task_parts(task)


def _parts() -> list[str]:
	return frappe.get_all("Item", filters={"rental_spare_part": 1, "disabled": 0}, pluck="name")


def stock_levels(warehouse: str | None = None) -> list[dict]:
	"""On-hand quantity of every spare part, per warehouse, with its reorder level and a low flag."""
	if not frappe.has_permission("Item", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	items = _parts()
	if not items:
		return []
	bins = frappe.get_all(
		"Bin",
		filters={"item_code": ["in", items], **({"warehouse": warehouse} if warehouse else {})},
		fields=["item_code", "warehouse", "actual_qty", "reserved_qty"],
	)
	levels = {
		(r.parent, r.warehouse): flt(r.warehouse_reorder_level)
		for r in frappe.get_all(
			"Item Reorder",
			filters={"parent": ["in", items]},
			fields=["parent", "warehouse", "warehouse_reorder_level"],
		)
	}
	names = dict(frappe.get_all("Item", {"name": ["in", items]}, ["name", "item_name"], as_list=True))
	out = []
	for b in bins:
		level = levels.get((b.item_code, b.warehouse), 0.0)
		out.append(
			{
				"item_code": b.item_code,
				"item_name": names.get(b.item_code),
				"warehouse": b.warehouse,
				"qty": flt(b.actual_qty),
				"reorder_level": level,
				"low": bool(level and flt(b.actual_qty) <= level),
			}
		)
	have = {r["item_code"] for r in out}
	out += [  # parts with no stock record yet are out of stock
		{
			"item_code": i,
			"item_name": names.get(i),
			"warehouse": None,
			"qty": 0.0,
			"reorder_level": 0.0,
			"low": True,
		}
		for i in items
		if i not in have and not warehouse
	]
	return sorted(out, key=lambda r: (not r["low"], r["item_code"], r["warehouse"] or ""))


def low_stock(warehouse: str | None = None) -> list[dict]:
	return [r for r in stock_levels(warehouse) if r["low"]]
