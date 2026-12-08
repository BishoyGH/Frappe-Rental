"""Staff view endpoints: today board, activity feed, filters, home layout, unit 360 (F091, F094, F100, F101, F105)."""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services.core import staff_views


def _staff() -> None:
	require_staff()


@frappe.whitelist(methods=["GET", "POST"])
def today_board() -> dict:
	_staff()
	return staff_views.today_board()


@frappe.whitelist(methods=["GET", "POST"])
def activity_feed(
	event: str | None = None, customer: str | None = None, days: int = 7, limit: int = 50
) -> list:
	_staff()
	return staff_views.activity_feed(event, customer, days, limit)


@frappe.whitelist(methods=["GET", "POST"])
def list_filters(view: str | None = None):
	_staff()
	return staff_views.saved_filters(view)


@frappe.whitelist(methods=["POST"])
def save_filter(view: str, name: str, filters: str | dict) -> list:
	_staff()
	return staff_views.save_filter(
		view, name, frappe.parse_json(filters) if isinstance(filters, str) else filters
	)


@frappe.whitelist(methods=["POST"])
def delete_filter(view: str, name: str) -> list:
	_staff()
	return staff_views.delete_filter(view, name)


@frappe.whitelist(methods=["GET", "POST"])
def home_layout() -> dict:
	_staff()
	return staff_views.home_layout()


@frappe.whitelist(methods=["GET", "POST"])
def unit_360(unit: str, days: int = 30) -> dict:
	_staff()
	return staff_views.unit_360(unit, days)


@frappe.whitelist(methods=["GET", "POST"])
def commands() -> list:
	"""Command palette entries this user may open (F092)."""
	_staff()
	from frappe_rental.services.setup import commands as palette

	return palette.available()
