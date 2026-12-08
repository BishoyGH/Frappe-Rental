"""iCal endpoints (F141): a secret-token feed per unit, and staff controls."""

from urllib.parse import quote

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.services.core import ical


def _unit(unit: str, ptype: str):
	if not frappe.has_permission("Rental Unit", ptype, unit):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def feed(unit: str, token: str) -> None:
	"""The unit's busy calendar as .ics, for other systems to subscribe to."""
	frappe.response["filename"] = "calendar.ics"
	frappe.response["filecontent"] = ical.feed(unit, token).encode()
	frappe.response["type"] = "download"
	frappe.response["display_content_as"] = "inline"


@frappe.whitelist(methods=["POST"])
def enable_export(unit: str) -> dict:
	"""Staff: create (or return) the secret feed URL of a unit."""
	_unit(unit, "write")
	token = ical.ensure_token(unit)
	path = f"/api/method/frappe_rental.api.ical.feed?unit={quote(unit)}&token={token}"
	return {"url": frappe.utils.get_url(path)}


@frappe.whitelist(methods=["POST"])
def import_now(unit: str) -> dict:
	"""Staff: import the unit's external calendar now."""
	_unit(unit, "write")
	return ical.sync(unit)
