"""Pause and resume billing for a booking (F045): a billing holiday.

``pause`` marks every Planned schedule row whose invoice date falls in the holiday as Skipped, with a note, so
the daily invoice run leaves it alone. ``resume`` puts the rows it paused back to Planned (only those, never rows
a person skipped or that are already invoiced). Both are safe to run twice. Amounts are not changed: a skipped
row is simply not billed, and staff can edit the schedule if the holiday should move the money instead.
"""

import frappe
from frappe import _
from frappe.utils import getdate

ROW = "Rental Billing Schedule"
NOTE = "Billing holiday"


def _booking(name: str):
	if not frappe.db.exists("Rental Booking", name):
		frappe.throw(_("Booking {0} not found").format(name), frappe.DoesNotExistError)
	if not frappe.has_permission("Rental Booking", "write", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _rows(booking: str, status: str, note=None, start=None, end=None) -> list[str]:
	filters = {"parent": booking, "parenttype": "Rental Booking", "status": status}
	if note:
		filters["adjustment_note"] = note
	if start and end:
		filters["invoice_date"] = ["between", [start, end]]
	return frappe.get_all(ROW, filters=filters, pluck="name")


def pause(booking: str, from_date, to_date) -> dict:
	_booking(booking)
	start, end = getdate(from_date), getdate(to_date)
	if end < start:
		frappe.throw(_("The holiday must end on or after its start"))
	rows = _rows(booking, "Planned", start=start, end=end)
	for name in rows:
		frappe.db.set_value(ROW, name, {"status": "Skipped", "adjustment_note": NOTE})
	return {"paused": len(rows)}


def resume(booking: str, from_date=None, to_date=None) -> dict:
	_booking(booking)
	start = getdate(from_date) if from_date else None
	end = getdate(to_date) if to_date else None
	rows = (
		_rows(booking, "Skipped", note=NOTE, start=start, end=end)
		if start and end
		else _rows(booking, "Skipped", note=NOTE)
	)
	for name in rows:
		frappe.db.set_value(ROW, name, {"status": "Planned", "adjustment_note": None})
	return {"resumed": len(rows)}
