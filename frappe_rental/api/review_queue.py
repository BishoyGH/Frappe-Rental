"""Review queue API (F334): everything waiting on a manager, with bulk approve and bulk edit."""

import frappe

from frappe_rental.permissions import require_perm
from frappe_rental.services.contracts import renewal_requests
from frappe_rental.services.core import review_queue


def _staff() -> None:
	require_perm("Rental Contract", "read")


@frappe.whitelist(methods=["GET", "POST"])
def queue(kind: str | None = None) -> dict:
	_staff()
	return review_queue.queue(kind or None)


@frappe.whitelist(methods=["POST"])
def decide_many(items: str | list, approve: int | bool = 1, note: str | None = None) -> dict:
	"""Approve or reject a selection. The services check the rights; a refused item is reported, not fatal."""
	_staff()
	return review_queue.decide_many(frappe.parse_json(items), bool(int(approve)), note)


@frappe.whitelist(methods=["POST"])
def set_renewal_term(names: str | list, term_months: int) -> dict:
	_staff()
	return review_queue.set_renewal_term(frappe.parse_json(names), term_months)


@frappe.whitelist(methods=["POST"])
def decide_renewal(name: str, approve: int | bool = 1, note: str | None = None) -> dict:
	_staff()
	return renewal_requests.decide(name, bool(int(approve)), note)
