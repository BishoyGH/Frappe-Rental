"""Coptic and Egyptian calendar events as seasons and closing-day blocks (F260); extra calendar labels (F259)."""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.core import calendars, seasons


def _can(doctype: str, ptype: str) -> None:
	if not frappe.has_permission(doctype, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _kinds(kinds) -> list[str] | None:
	kinds = frappe.parse_json(kinds) if isinstance(kinds, str) and kinds else kinds
	if kinds is None:
		return None
	if not isinstance(kinds, list) or not set(kinds) <= set(calendars.KINDS):
		frappe.throw(_("Unknown kind of event"))
	return kinds


@frappe.whitelist(methods=["GET", "POST"])
def events(year: int, kinds: str | list | None = None) -> dict:
	_can(seasons.DOCTYPE, "read")
	return {
		"year": int(year),
		"events": calendars.events_for(int(year), _kinds(kinds)),
		"can_edit": bool(frappe.has_permission(seasons.DOCTYPE, "create")),
	}


@frappe.whitelist(methods=["POST"])
def import_seasons(year: int, kinds: str | list | None = None) -> dict:
	_can(seasons.DOCTYPE, "create")
	return calendars.import_as_seasons(int(year), _kinds(kinds))


@frappe.whitelist(methods=["POST"])
def block_days(year: int, keys: str | list, units: str | list | None = None) -> dict:
	_can("Rental Block", "create")
	keys = frappe.parse_json(keys) if isinstance(keys, str) else keys
	units = frappe.parse_json(units) if isinstance(units, str) and units else units
	if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
		frappe.throw(_("keys must be a list of event keys"))
	if units is not None and not (isinstance(units, list) and all(isinstance(u, str) for u in units)):
		frappe.throw(_("units must be a list of unit names"))
	return calendars.block_closing_days(int(year), keys, units)


@frappe.whitelist(methods=["GET", "POST"])
def label(date: str, mode: str | None = None) -> str:
	"""The extra calendar date for one day (for emails, PDFs and the portal to show)."""
	require_signed_in()
	if mode is not None and mode not in calendars.MODES:
		frappe.throw(_("Unknown calendar"))
	return calendars.date_with_calendar(date, mode)
