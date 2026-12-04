"""Unit lifecycle: straight-line depreciation and resale (F222).

A unit with a purchase cost, purchase date and useful life depreciates evenly down to its salvage value.
``book_value`` is the cost minus depreciation to a date (never below salvage, never above cost). ``sell``
records the sale date and price, retires the unit and returns the gain or loss against the book value on the
sale date. Selling twice is refused. Posting the depreciation to the ledger is left to ERPNext Asset.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, nowdate

UNIT = "Rental Unit"
ROLES = ("Rental Admin", "Rental Manager", "Rental Accountant", "System Manager")


def check_permission() -> None:
	if not set(ROLES) & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def book_value(unit: str, on=None) -> dict:
	doc = frappe.db.get_value(
		UNIT,
		unit,
		["purchase_cost", "purchase_date", "useful_life_years", "salvage_value", "sold_on"],
		as_dict=True,
	)
	if not doc:
		frappe.throw(_("Unit {0} not found").format(unit))
	cost, salvage = flt(doc.purchase_cost), min(flt(doc.salvage_value), flt(doc.purchase_cost))
	on = getdate(on or doc.sold_on or nowdate())
	depreciable = cost - salvage
	months = cint(doc.useful_life_years) * 12
	if not (doc.purchase_date and months and depreciable > 0):
		return {"cost": cost, "depreciation": 0.0, "book_value": cost, "monthly": 0.0}
	bought = getdate(doc.purchase_date)
	elapsed = max(
		0, (on.year - bought.year) * 12 + on.month - bought.month - (1 if on.day < bought.day else 0)
	)
	monthly = depreciable / months
	depreciation = min(depreciable, monthly * elapsed)
	return {
		"cost": cost,
		"depreciation": flt(depreciation, 2),
		"book_value": flt(cost - depreciation, 2),
		"monthly": flt(monthly, 2),
	}


def schedule(unit: str) -> list[dict]:
	"""Year-end book values over the useful life."""
	doc = frappe.db.get_value(UNIT, unit, ["purchase_date", "useful_life_years"], as_dict=True)
	if not (doc and doc.purchase_date and cint(doc.useful_life_years)):
		return []
	bought = getdate(doc.purchase_date)
	out = []
	for year in range(1, cint(doc.useful_life_years) + 1):
		on = bought.replace(year=bought.year + year)
		out.append({"year": year, "on": on, **book_value(unit, on)})
	return out


def sell(unit: str, price: float, on=None) -> dict:
	check_permission()
	if frappe.db.get_value(UNIT, unit, "sold_on"):
		frappe.throw(_("Unit {0} is already sold").format(unit))
	on = getdate(on or nowdate())
	value = book_value(unit, on)
	frappe.db.set_value(
		UNIT, unit, {"sold_on": on, "resale_value": flt(price), "status": "Retired"}, update_modified=True
	)
	return {
		"book_value": value["book_value"],
		"price": flt(price),
		"gain": flt(flt(price) - value["book_value"], 2),
	}
