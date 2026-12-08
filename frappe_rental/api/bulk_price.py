"""Bulk price update endpoints (F033)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_staff
from frappe_rental.services.billing import price_audit
from frappe_rental.services.core import bulk_price


def _allowed() -> None:
	if not frappe.has_permission("Rental Rate Card", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def preview(percent: float, effective_from: str | None = None, rate_cards: str | list | None = None) -> list:
	_allowed()
	cards = frappe.parse_json(rate_cards) if isinstance(rate_cards, str) else rate_cards
	return bulk_price.preview(percent, effective_from, cards)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def apply_change(
	percent: float, effective_from: str | None = None, rate_cards: str | list | None = None
) -> dict:
	_allowed()
	cards = frappe.parse_json(rate_cards) if isinstance(rate_cards, str) else rate_cards
	return bulk_price.apply(percent, effective_from, cards)


@frappe.whitelist(methods=["GET", "POST"])
def price_history(rate_card: str, limit: int = 100) -> list:
	"""Rate changes of one rate card (F038)."""
	require_staff()
	return price_audit.history(rate_card, limit)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def rollback_price_change(rate_card: str, change: str) -> dict:
	"""Put back the old values of one logged price change (F038)."""
	require_staff()
	return price_audit.rollback(rate_card, change)
