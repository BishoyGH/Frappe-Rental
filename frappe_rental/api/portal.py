"""My bookings portal endpoints (T37). Signed-in customers only; ownership is checked in ``services.portal``."""

import frappe
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.contracts import contract_views
from frappe_rental.services.core import addons, portal
from frappe_rental.services.setup.idempotency import idempotent


def _signed_in() -> None:
	require_signed_in()


@frappe.whitelist(methods=["GET", "POST"])
def listing(start: int = 0, page_length: int = 20) -> dict:
	_signed_in()
	return portal.listing(start, page_length)


@frappe.whitelist(methods=["GET", "POST"])
def documents() -> list[dict]:
	"""All invoices and contracts of my bookings in one place (F085)."""
	_signed_in()
	return portal.documents_index()


@frappe.whitelist(methods=["GET", "POST"])
def detail(name: str) -> dict:
	_signed_in()
	return portal.detail(name)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60)
def change(name: str, from_datetime: str, to_datetime: str) -> dict:
	_signed_in()
	return portal.change(name, from_datetime, to_datetime)


@frappe.whitelist(methods=["GET", "POST"])
def cancel_preview(name: str) -> dict:
	_signed_in()
	return portal.cancel_preview(name)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60)
def cancel(name: str) -> dict:
	_signed_in()
	return portal.cancel(name)


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=30, seconds=60)
def download(name: str, kind: str, ref: str) -> None:
	_signed_in()
	portal.download(name, kind, ref)


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=30, seconds=60)
def download_contract(name: str) -> None:
	_signed_in()
	contract_views.download(name)


@frappe.whitelist(methods=["GET", "POST"])
def checkin_status(name: str) -> dict:
	from frappe_rental.services.core import self_checkin

	_signed_in()
	return self_checkin.status(name)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def submit_checkin(
	name: str, id_type: str, id_number: str, id_file: str, signed_by: str, accept: bool = False
) -> dict:
	from frappe_rental.services.core import self_checkin

	_signed_in()
	return self_checkin.submit(name, id_type, id_number, id_file, signed_by, frappe.parse_json(accept))


@frappe.whitelist(methods=["GET", "POST"])
def calendar_invite(name: str) -> dict:
	"""The booking as an .ics file the customer can add to a calendar (F119)."""
	_signed_in()
	return portal.calendar_invite(name)


@frappe.whitelist(methods=["GET", "POST"])
def extension_quote(name: str, to_datetime: str) -> dict:
	"""Price of extending my booking to a later end, shown before asking (F087)."""
	_signed_in()
	return portal.extension_quote(name, to_datetime)


@frappe.whitelist(methods=["GET", "POST"])
def addons_offered(name: str) -> dict:
	"""Extras I can still buy for my booking, and the ones I already bought (F082)."""
	_signed_in()
	return addons.offered(name)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60)
@idempotent
def buy_addon(name: str, charge: str, qty: int = 1) -> dict:
	_signed_in()
	return addons.buy(name, charge, int(qty))
