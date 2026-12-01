"""Audit trail endpoints (F169). Rental Admin and System Manager only."""

import frappe

from frappe_rental.services import audit


@frappe.whitelist(methods=["GET", "POST"])
def changes(
	doctype: str | None = None,
	name: str | None = None,
	user: str | None = None,
	from_date: str | None = None,
	to_date: str | None = None,
	limit: int = 200,
) -> list[dict]:
	return audit.changes(doctype, name, user, from_date, to_date, limit)


@frappe.whitelist(methods=["GET", "POST"])
def export(
	doctype: str | None = None,
	name: str | None = None,
	user: str | None = None,
	from_date: str | None = None,
	to_date: str | None = None,
) -> str:
	"""The same changes as CSV text."""
	return audit.export_csv(doctype=doctype, name=name, user=user, from_date=from_date, to_date=to_date)
