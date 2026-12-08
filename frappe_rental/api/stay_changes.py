"""Mid-stay changes on a confirmed booking (F014, F046) and split billing (F047). Thin: permission, validate, call."""

import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.billing import split_billing
from frappe_rental.services.core import split_stay
from frappe_rental.services.setup.idempotency import idempotent


def _need(booking: str) -> None:
	if not booking or not frappe.has_permission("Rental Booking", "write", booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
@idempotent
def move_unit(booking: str, row: int, to_unit: str, at: str | None = None, reason: str | None = None) -> dict:
	_need(booking)
	return split_stay.move(booking, int(row), to_unit, at, reason)


@frappe.whitelist(methods=["GET", "POST"])
def quote_swap(booking: str, row: int, new_item: str, at: str | None = None) -> dict:
	require_staff()
	return split_stay.quote_swap(booking, int(row), new_item, at)


@frappe.whitelist(methods=["POST"])
@idempotent
def swap_item(
	booking: str,
	row: int,
	new_item: str,
	to_unit: str | None = None,
	at: str | None = None,
	reason: str | None = None,
) -> dict:
	_need(booking)
	return split_stay.swap(booking, int(row), new_item, to_unit, at, reason)


@frappe.whitelist(methods=["GET", "POST"])
def stay_history(booking: str) -> list[dict]:
	require_staff()
	return split_stay.history(booking)


@frappe.whitelist(methods=["GET", "POST"])
def payer_invoices(booking: str) -> dict:
	require_staff()
	return {"payers": split_billing.payers_of(booking), "invoices": split_billing.invoices(booking)}


@frappe.whitelist(methods=["POST"])
def set_payers(booking: str, payers: list | str | None = None) -> list[dict]:
	require_staff()
	if isinstance(payers, str):
		payers = frappe.parse_json(payers)
	return split_billing.set_payers(booking, payers or [])
