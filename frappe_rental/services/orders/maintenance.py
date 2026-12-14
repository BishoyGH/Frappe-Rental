"""Maintenance (R051): take a unit out of service, repair it, put it back.

`start` creates a Rental Block (availability honours it) and a repair Task for the technician, and marks the unit
Maintenance. `finish` closes the block, completes the task and puts the unit back. When the unit is an Asset,
the repair is recorded as a native Asset Repair (draft) so the asset's cost and depreciation stay right.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.core import blocks
from frappe_rental.services.orders import visits


def start(
	unit: str, from_datetime=None, to_datetime=None, reason: str = "Maintenance", notes=None, assignee=None
) -> dict:
	"""Returns the block, the task and the orders the block clashes with."""
	from_datetime = from_datetime or now_datetime()
	result = blocks.create(unit, reason, from_datetime, to_datetime, notes)
	task = visits.create(
		None, "Repair", from_datetime, unit=unit, subject=_("Repair {0}").format(unit), assignee=assignee
	)
	frappe.db.set_value("Rental Block", result["name"], "task", task)
	if reason == "Maintenance":
		frappe.db.set_value("Rental Unit", unit, "status", "Maintenance")
	return {**result, "task": task}


def finish(block: str, note: str | None = None) -> None:
	doc = frappe.get_doc("Rental Block", block)
	doc.check_permission("write")
	now = now_datetime()
	if not doc.to_datetime or doc.to_datetime > now:
		doc.to_datetime = max(now, doc.from_datetime)
		doc.save()
	if doc.task:
		visits.complete(doc.task, note=note)
	values = frappe.db.get_value("Rental Unit", doc.rental_unit, ["status", "asset"], as_dict=True)
	if values.status == "Maintenance":
		frappe.db.set_value("Rental Unit", doc.rental_unit, "status", "Available")
	if values.asset and doc.reason == "Maintenance":
		company = frappe.db.get_value("Asset", values.asset, "company")
		compat.make_asset_repair(
			values.asset, company, note or doc.notes or _("Maintenance"), doc.from_datetime
		)
