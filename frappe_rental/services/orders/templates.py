"""Booking templates (R053): save an order's lines and length, then start new orders from it."""

import json

import frappe
from frappe import _
from frappe.utils import add_to_date, flt, get_datetime

from frappe_rental.services.core import availability

MAX_LINES = 50


def _lines(template) -> list[dict]:
	try:
		rows = json.loads(template.lines_json or "[]")
	except ValueError:
		rows = None
	if not isinstance(rows, list):
		frappe.throw(_("The template lines are not valid"))
	return rows


def validate_definition(doc) -> None:
	rows = _lines(doc)
	if not rows or len(rows) > MAX_LINES:
		frappe.throw(_("A template needs between 1 and {0} lines").format(MAX_LINES))
	for row in rows:
		if not isinstance(row, dict) or not frappe.db.exists("Rental Item", row.get("rental_item")):
			frappe.throw(_("Every template line needs a valid Rental Item"))
		if flt(row.get("qty", 1)) <= 0:
			frappe.throw(_("Quantity must be above zero"))
	if flt(doc.duration_hours) <= 0:
		frappe.throw(_("Duration must be above zero"))


def save_from_order(order, template_name: str, description: str | None = None) -> str:
	if not (template_name or "").strip():
		frappe.throw(_("Give the template a name"))
	if not order.end_datetime:
		frappe.throw(_("An open-ended order has no length to save"))
	rows = [
		{"rental_item": ln.rental_item, "rental_unit": ln.rental_unit, "qty": ln.qty or 1}
		for ln in order.lines
		if ln.rental_item
	]
	hours = (get_datetime(order.end_datetime) - get_datetime(order.start_datetime)).total_seconds() / 3600
	doc = frappe.get_doc(
		{
			"doctype": "Rental Booking Template",
			"template_name": template_name.strip()[:140],
			"rental_type": order.rental_type,
			"location": order.location,
			"duration_hours": hours,
			"description": description,
			"lines_json": json.dumps(rows),
		}
	)
	doc.insert()
	return doc.name


def order_values(name: str, customer: str, start) -> dict:
	"""Values for a new Rental Order from a template. A saved unit is kept only if it is free on the new dates."""
	template = frappe.get_doc("Rental Booking Template", name)
	template.check_permission("read")
	begin = get_datetime(start)
	end = add_to_date(begin, hours=flt(template.duration_hours))
	rows = []
	for row in _lines(template):
		line = {"rental_item": row["rental_item"], "qty": row.get("qty") or 1}
		unit = row.get("rental_unit")
		if unit and availability.is_available(unit, begin, end, line["qty"], template.rental_type):
			line["rental_unit"] = unit
		rows.append(line)
	return {
		"customer": customer,
		"rental_type": template.rental_type,
		"location": template.location,
		"start_datetime": begin,
		"end_datetime": end,
		"open_ended": 0,
		"lines": rows,
	}
