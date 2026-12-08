"""Seasons for the calendar editor (F037): list, add, and import holidays from an ERPNext Holiday List.

Each holiday becomes a one day Rental Season named ``<prefix><holiday description> <date>``, so rate card rows can
name it. Importing twice adds nothing new.
"""

import frappe
from frappe import _
from frappe.utils import getdate

DOCTYPE = "Rental Season"


def listing() -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		fields=["name", "season_name", "from_date", "to_date", "description"],
		order_by="from_date asc",
		limit=500,
	)


def save(values: dict) -> str:
	name = (values.get("season_name") or "").strip()
	if not name:
		frappe.throw(_("Give the season a name"))
	start, end = getdate(values.get("from_date")), getdate(values.get("to_date"))
	if end < start:
		frappe.throw(_("The season cannot end before it starts"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"season_name": name,
			"from_date": start,
			"to_date": end,
			"description": values.get("description") or None,
		}
	)
	doc.insert()
	return doc.name


def holiday_lists() -> list[str]:
	return frappe.get_all("Holiday List", pluck="name", order_by="name asc", limit=200)


def import_holidays(holiday_list: str, prefix: str = "") -> dict:
	"""Create a season per holiday of the list that has none yet. Returns the counts and the new names."""
	if not frappe.has_permission("Holiday List", "read", holiday_list):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	rows = frappe.get_all(
		"Holiday",
		filters={"parent": holiday_list, "parenttype": "Holiday List"},
		fields=["holiday_date", "description"],
		order_by="holiday_date asc",
		limit=1000,
	)
	created, skipped = [], 0
	for row in rows:
		name = f"{prefix}{(row.description or _('Holiday')).strip()} {row.holiday_date}"
		if frappe.db.exists(DOCTYPE, name):
			skipped += 1
			continue
		created.append(
			save(
				{
					"season_name": name,
					"from_date": row.holiday_date,
					"to_date": row.holiday_date,
					"description": _("Imported from {0}").format(holiday_list),
				}
			)
		)
	return {"created": created, "skipped": skipped}
