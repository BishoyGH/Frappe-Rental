"""Recall and out-of-service flag (F227): take a unit out of use and find the future bookings it breaks.

``flag`` adds an open-ended Maintenance Rental Block from the chosen moment (so nothing new can be booked on the
unit), sets the unit to Maintenance, and writes a comment on every held or confirmed booking that still needs the
unit so staff can reassign it. Running it again for a unit that is already flagged only reports. ``clear`` ends
the block and puts the unit back in service.
"""

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime

MARK = "Out of service"


def affected_bookings(unit: str, from_datetime=None) -> list[dict]:
	"""Held or confirmed bookings with a line on ``unit`` that end after ``from_datetime`` (default now)."""
	start = get_datetime(from_datetime or now_datetime())
	rows = frappe.db.sql(
		"""select distinct b.name, b.customer, b.status, b.from_datetime, b.to_datetime
		from `tabRental Booking` b join `tabRental Booking Line` l on l.parent = b.name
		where l.rental_unit = %s and b.docstatus < 2 and b.status in ('Hold', 'Confirmed')
		and b.to_datetime > %s order by b.from_datetime""",
		(unit, start),
		as_dict=True,
	)
	return rows


def _open_block(unit: str) -> str | None:
	return frappe.db.get_value(
		"Rental Block",
		{
			"rental_unit": unit,
			"reason": "Maintenance",
			"to_datetime": ["is", "not set"],
			"notes": ["like", f"{MARK}%"],
		},
	)


def flag(unit: str, reason: str, from_datetime=None) -> dict:
	"""Take the unit out of service. Safe to run twice: a second run reuses the open block."""
	if not frappe.db.exists("Rental Unit", unit):
		frappe.throw(_("Unknown unit {0}").format(unit))
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Give a reason for taking the unit out of service"))
	start = get_datetime(from_datetime or now_datetime())
	block = _open_block(unit)
	created = not block
	if created:
		doc = frappe.get_doc(
			{
				"doctype": "Rental Block",
				"rental_unit": unit,
				"reason": "Maintenance",
				"from_datetime": start,
				"notes": f"{MARK}: {reason}",
			}
		)
		doc.flags.ignore_permissions = True  # the caller checked write access on the unit
		doc.insert()
		block = doc.name
		frappe.db.set_value("Rental Unit", unit, "status", "Maintenance")
	affected = affected_bookings(unit, start)
	if created:
		for row in affected:
			frappe.get_doc("Rental Booking", row.name).add_comment(
				"Info", _("Unit {0} is out of service: {1}. Reassign this booking.").format(unit, reason)
			)
	return {"block": block, "created": created, "affected": affected}


def clear(unit: str) -> bool:
	"""Put the unit back in service. Returns False when it was not flagged."""
	name = _open_block(unit)
	if not name:
		return False
	block = frappe.get_doc("Rental Block", name)
	block.to_datetime = now_datetime()
	block.flags.ignore_permissions = True  # the caller checked write access on the unit
	block.save()
	frappe.db.set_value("Rental Unit", unit, "status", "Available")
	return True
