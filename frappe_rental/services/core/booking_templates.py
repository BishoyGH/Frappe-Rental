"""Booking templates (F003): save a booking's items, units and duration, then start new bookings from it.

A template keeps the lines as JSON (item, optional unit, quantity). ``booking_data`` turns it into booking form
values for a chosen customer and start, dropping any unit that is not free on the new dates (as for book again).
"""

import json

import frappe
from frappe import _
from frappe.utils import add_to_date, flt, get_datetime

MAX_LINES = 50


def _lines(template) -> list[dict]:
	try:
		lines = json.loads(template.lines_json or "[]")
	except ValueError:
		frappe.throw(_("The template lines are not valid"))
	if not isinstance(lines, list):
		frappe.throw(_("The template lines are not valid"))
	return lines


def validate_definition(doc) -> None:
	lines = _lines(doc)
	if not lines or len(lines) > MAX_LINES:
		frappe.throw(_("A template needs between 1 and {0} lines").format(MAX_LINES))
	for ln in lines:
		if not isinstance(ln, dict) or not frappe.db.exists("Rental Item", ln.get("rental_item")):
			frappe.throw(_("Every template line needs a valid Rental Item"))
		if flt(ln.get("qty", 1)) <= 0:
			frappe.throw(_("Quantity must be above zero"))
	if flt(doc.duration_hours) <= 0:
		frappe.throw(_("Duration must be above zero"))


def save_from_booking(booking, template_name: str, description: str | None = None) -> str:
	if not (template_name or "").strip():
		frappe.throw(_("Give the template a name"))
	lines = [
		{"rental_item": ln.rental_item, "rental_unit": ln.rental_unit, "qty": ln.qty or 1}
		for ln in booking.lines
	]
	hours = (get_datetime(booking.to_datetime) - get_datetime(booking.from_datetime)).total_seconds() / 3600
	doc = frappe.get_doc(
		{
			"doctype": "Rental Booking Template",
			"template_name": template_name.strip()[:140],
			"rental_type": booking.rental_type,
			"location": booking.location,
			"duration_hours": hours,
			"description": description,
			"lines_json": json.dumps(lines),
		}
	)
	doc.insert()
	return doc.name


def booking_data(name: str, customer: str, from_datetime) -> dict:
	from frappe_rental.services.core import availability

	template = frappe.get_doc("Rental Booking Template", name)
	template.check_permission("read")
	start = get_datetime(from_datetime)
	end = add_to_date(start, hours=flt(template.duration_hours))
	lines = []
	for ln in _lines(template):
		line = {"rental_item": ln["rental_item"], "qty": ln.get("qty") or 1}
		unit = ln.get("rental_unit")
		if unit and availability.is_available(unit, start, end, line["qty"], template.rental_type):
			line["rental_unit"] = unit
		lines.append(line)
	return {
		"customer": customer,
		"rental_type": template.rental_type,
		"location": template.location,
		"from_datetime": start,
		"to_datetime": end,
		"lines": lines,
	}
