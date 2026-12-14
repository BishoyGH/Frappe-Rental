"""Blocks from the calendar (F013): take a unit out of use for a period and see what it collides with.

``create`` adds a Rental Block (the availability engine already honours blocks) and returns the held or
confirmed orders that overlap it, so staff can move them. ``remove`` deletes a block.
"""

import frappe
from frappe import _
from frappe.utils import get_datetime

DOCTYPE = "Rental Block"


def clashes(unit: str, start, end) -> list[dict]:
	return frappe.db.sql(
		"""select distinct b.name, b.customer, b.status, b.start_datetime, b.end_datetime
		from `tabRental Order` b join `tabRental Order Line` l on l.parent = b.name
		where l.rental_unit = %s and b.status in ('Hold', 'Confirmed', 'Active')
		and b.start_datetime < %s and (b.end_datetime is null or b.end_datetime > %s)
		order by b.start_datetime""",
		(unit, end, start),
		as_dict=True,
	)


def list_blocks(from_datetime, to_datetime, unit: str | None = None) -> list[dict]:
	filters = {"from_datetime": ["<", to_datetime]}
	if unit:
		filters["rental_unit"] = unit
	rows = frappe.get_list(
		DOCTYPE,
		filters=filters,
		fields=["name", "rental_unit", "reason", "from_datetime", "to_datetime", "notes"],
		order_by="from_datetime",
		limit_page_length=500,
	)
	start = get_datetime(from_datetime)
	return [r for r in rows if not r.to_datetime or get_datetime(r.to_datetime) > start]


def create(unit: str, reason: str, from_datetime, to_datetime=None, notes: str | None = None) -> dict:
	if not frappe.db.exists("Rental Unit", unit):
		frappe.throw(_("Unknown unit {0}").format(unit))
	start = get_datetime(from_datetime)
	end = get_datetime(to_datetime) if to_datetime else None
	if end and end <= start:
		frappe.throw(_("The block ends before it starts"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_unit": unit,
			"reason": reason or "Maintenance",
			"from_datetime": start,
			"to_datetime": end,
			"notes": notes,
		}
	)
	doc.insert()
	far = end or get_datetime("2999-12-31")
	return {"name": doc.name, "clashes": clashes(unit, start, far)}


def remove(name: str) -> dict:
	doc = frappe.get_doc(DOCTYPE, name)
	if not frappe.has_permission(DOCTYPE, "delete", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	frappe.delete_doc(DOCTYPE, name)
	return {"name": name, "deleted": True}
