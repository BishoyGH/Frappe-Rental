"""Command palette entries (F092): the screens and actions a staff user may open, filtered by permission."""

import frappe
from frappe import _

# (id, label, route, doctype that must be readable or None)
COMMANDS = (
	("bookings", "Bookings", "/bookings", "Rental Booking"),
	("new_booking", "New booking", "/bookings/new", "Rental Booking"),
	("calendar", "Calendar", "/calendar", "Rental Booking"),
	("availability", "Availability", "/availability", "Rental Unit"),
	("handovers", "Handovers", "/handovers", "Rental Handover"),
	("contracts", "Contracts", "/contracts", "Rental Contract"),
	("reports", "Reports", "/reports", "Rental Booking"),
	("settings", "Settings", "/settings", "Rental Settings"),
)


def available() -> list[dict]:
	return [
		{"id": cid, "label": _(label), "route": route}
		for cid, label, route, doctype in COMMANDS
		if not doctype or frappe.has_permission(doctype, "read")
	]
