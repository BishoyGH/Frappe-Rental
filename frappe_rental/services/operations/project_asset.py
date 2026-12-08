"""ERPNext Project and Asset sync for long-term rentals (F156).

When a Rental Contract becomes Active, ``sync`` makes one ERPNext Project for it (the place to book time, tasks and
costs against a long rental) and marks the Assets of the units it covers as rented: ``rental_customer`` and
``rental_contract`` on the Asset. Terminating the contract (``release``) completes the Project and clears the Asset
marks that still point at this contract. Both are safe to run twice and need no setting.

``economics`` answers the question a long rental raises: for each asset on the contract, what it cost, what it is
worth now (ERPNext's depreciated value), and what the contract has invoiced so far.

Units come from the contract's allocations and its bookings. Units without an Asset are skipped.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate

from frappe_rental.compat import erpnext as compat

CONTRACT = "Rental Contract"


def contract_units(contract: str) -> list[str]:
	"""Units on the contract: reserved allocations, plus the units of its bookings' lines."""
	units = set()
	for row in frappe.get_all(
		"Rental Contract Allocation",
		filters={"parent": contract, "parenttype": CONTRACT},
		fields=["rental_unit", "status"],
	):
		if row.rental_unit and row.status != "Released":
			units.add(row.rental_unit)
	for booking in frappe.get_all(
		"Rental Booking", {"rental_contract": contract, "docstatus": 1}, pluck="name"
	):
		units.update(
			u for u in frappe.get_all("Rental Booking Line", {"parent": booking}, pluck="rental_unit") if u
		)
	return sorted(units)


def _assets(units: list[str]) -> dict[str, str]:
	if not units:
		return {}
	return {
		r.name: r.asset
		for r in frappe.get_all(
			"Rental Unit", {"name": ["in", units], "asset": ["is", "set"]}, ["name", "asset"]
		)
	}


def ensure_project(doc) -> str:
	name = frappe.db.get_value("Project", {"rental_contract": doc.name})
	if name:
		return name
	project = frappe.get_doc(
		{
			"doctype": "Project",
			"project_name": f"{doc.name} {doc.customer}"[:140],
			"customer": doc.customer,
			"company": doc.company,
			"expected_start_date": getdate(doc.start_date) if doc.start_date else None,
			"expected_end_date": getdate(doc.end_date) if doc.end_date and not doc.open_ended else None,
			"rental_contract": doc.name,
		}
	)
	project.flags.ignore_permissions = True  # made while the permission-checked contract is activated
	project.insert()
	return project.name


def sync(doc) -> dict:
	"""Project and Asset marks for an active contract."""
	project = ensure_project(doc)
	assets = _assets(contract_units(doc.name))
	for asset in assets.values():
		frappe.db.set_value(
			"Asset",
			asset,
			{"rental_customer": doc.customer, "rental_contract": doc.name},
			update_modified=False,
		)
	return {"project": project, "assets": sorted(assets.values())}


def release(doc) -> dict:
	"""Contract ended: complete the Project and clear this contract's marks on Assets."""
	project = frappe.db.get_value("Project", {"rental_contract": doc.name})
	if project:
		frappe.db.set_value("Project", project, "status", "Completed")
	cleared = frappe.get_all("Asset", {"rental_contract": doc.name}, pluck="name")
	for asset in cleared:
		frappe.db.set_value(
			"Asset", asset, {"rental_customer": None, "rental_contract": None}, update_modified=False
		)
	return {"project": project, "assets": cleared}


def economics(contract: str) -> dict:
	if not frappe.has_permission(CONTRACT, "read", contract):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	bookings = frappe.get_all("Rental Booking", {"rental_contract": contract, "docstatus": 1}, pluck="name")
	invoiced = 0.0
	if bookings:
		invoiced = flt(
			frappe.db.sql(
				"select sum(base_net_total) from `tabSales Invoice` where docstatus = 1 and rental_booking in %s",
				(tuple(bookings),),
			)[0][0]
		)
	rows = []
	for unit, asset in _assets(contract_units(contract)).items():
		cost_field = compat.asset_cost_field()
		a = frappe.db.get_value(
			"Asset", asset, [cost_field, "value_after_depreciation", "status"], as_dict=True
		)
		rows.append(
			{
				"unit": unit,
				"asset": asset,
				"cost": flt(a.get(cost_field), 2),
				"book_value": flt(a.value_after_depreciation, 2),
				"asset_status": a.status,
			}
		)
	cost = sum(r["cost"] for r in rows)
	return {
		"contract": contract,
		"project": frappe.db.get_value("Project", {"rental_contract": contract}),
		"assets": rows,
		"invoiced": flt(invoiced, 2),
		"asset_cost": flt(cost, 2),
		"recovered_percent": flt(invoiced / cost * 100, 1) if cost else None,
	}
