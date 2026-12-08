"""Audit trail endpoints (F169). Rental Admin and System Manager only."""

import frappe

from frappe_rental.permissions import require_admin
from frappe_rental.services.setup import audit


@frappe.whitelist(methods=["GET", "POST"])
def trail(
	doctype: str | None = None,
	name: str | None = None,
	user: str | None = None,
	from_date: str | None = None,
	to_date: str | None = None,
	limit: int = 200,
) -> list[dict]:
	require_admin()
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
	require_admin()
	return audit.export_csv(doctype=doctype, name=name, user=user, from_date=from_date, to_date=to_date)
