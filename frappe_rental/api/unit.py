import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.core import out_of_service, unit_assign, unit_expiry, unit_lifecycle
from frappe_rental.services.core import unit as unit_service


@frappe.whitelist(methods=["GET", "POST"])
def lookup(identifier: str) -> dict | None:
	"""Find a Rental Unit by unit code, barcode, serial, batch, asset or external id."""
	if not isinstance(identifier, str) or not identifier.strip():
		frappe.throw(_("Identifier is required"))
	if not frappe.has_permission("Rental Unit", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	name = unit_service.find_unit(identifier)
	if not name or not frappe.has_permission("Rental Unit", "read", doc=name):
		return None
	return frappe.db.get_value(
		"Rental Unit", name, ["name", "unit_name", "rental_item", "status", "location"], as_dict=True
	)


@frappe.whitelist(methods=["GET", "POST"])
def expiring_documents(days: int = 30) -> list[dict]:
	"""Staff: warranty, service, insurance and registration dates falling due (F223, F229)."""
	if not frappe.has_permission("Rental Unit", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return unit_expiry.due(days=max(0, min(int(days), 365)))


@frappe.whitelist(methods=["GET", "POST"])
def bookings_needing_unit(unit: str) -> list[dict]:
	"""Staff: future held or confirmed bookings that use this unit (F227)."""
	if not frappe.has_permission("Rental Unit", "read", doc=unit):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return out_of_service.affected_bookings(unit)


@frappe.whitelist(methods=["POST"])
def flag_out_of_service(unit: str, reason: str, from_datetime: str | None = None) -> dict:
	"""Staff: take a unit out of service (recall, breakdown) and list the bookings it affects (F227)."""
	if not frappe.has_permission("Rental Unit", "write", doc=unit):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return out_of_service.flag(unit, reason, from_datetime)


@frappe.whitelist(methods=["POST"])
def clear_out_of_service(unit: str) -> bool:
	"""Staff: put a flagged unit back in service (F227)."""
	if not frappe.has_permission("Rental Unit", "write", doc=unit):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return out_of_service.clear(unit)


@frappe.whitelist(methods=["GET", "POST"])
def best_unit(
	rental_item: str,
	from_datetime: str,
	to_datetime: str,
	strategy: str = "least_waste",
	location: str | None = None,
) -> dict:
	"""Staff: the free units of an item ranked by a strategy, best first (F016)."""
	if not frappe.has_permission("Rental Unit", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	ranked = unit_assign.rank(rental_item, from_datetime, to_datetime, strategy, location)
	return {"best": ranked[0] if ranked else None, "ranked": ranked}


@frappe.whitelist(methods=["GET", "POST"])
def depreciation(unit: str, on: str | None = None) -> dict:
	"""Staff: cost, depreciation and book value of a unit, with the year-end schedule (F222)."""
	unit_lifecycle.check_permission()
	return {**unit_lifecycle.book_value(unit, on), "schedule": unit_lifecycle.schedule(unit)}


@frappe.whitelist(methods=["POST"])
def sell_unit(unit: str, price: float, on: str | None = None) -> dict:
	"""Staff: record the sale of a unit and retire it; returns the gain or loss (F222)."""
	require_staff()
	return unit_lifecycle.sell(unit, float(price), on)
