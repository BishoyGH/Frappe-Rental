"""Cash drawer API (F061). Staff only; the DocType permission decides who may use it."""

import frappe
from frappe import _

from frappe_rental.services.billing import cash_drawer


def _allowed(ptype: str = "write") -> None:
	if not frappe.has_permission(cash_drawer.DOCTYPE, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def drawer() -> dict:
	_allowed("read")
	doc = cash_drawer.current()
	return {"session": cash_drawer.state(doc) if doc else None, "history": cash_drawer.history()}


@frappe.whitelist(methods=["POST"])
def open_drawer(opening_float: float = 0) -> dict:
	_allowed("create")
	return cash_drawer.open_session(opening_float)


@frappe.whitelist(methods=["POST"])
def take_cash(kind: str, amount: float, booking: str | None = None, note: str | None = None) -> dict:
	_allowed()
	return cash_drawer.take(kind, amount, booking, note)


@frappe.whitelist(methods=["POST"])
def close_drawer(counted: float, note: str | None = None) -> dict:
	_allowed()
	return cash_drawer.close(counted, note)
