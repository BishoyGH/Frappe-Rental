"""Report packs API (F284, F291 to F294): the reports and cards that match the industries installed.

Every report checks the caller may read its DocType; saved periods are kept per user.
"""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services.operations import report_packs


@frappe.whitelist(methods=["GET", "POST"])
def catalogue() -> dict:
	"""Packs switched on for this site, each with its reports and cards, and the user's saved periods."""
	require_staff()
	return {"packs": report_packs.catalogue(), "filters": report_packs.saved_filters()}


@frappe.whitelist(methods=["GET", "POST"])
def cards(pack: str) -> list[dict]:
	require_staff()
	return report_packs.cards(pack)


@frappe.whitelist(methods=["GET", "POST"])
def run(report: str, from_date: str | None = None, to_date: str | None = None) -> dict:
	"""Run a report. Without dates the user's saved period is used, else the last 30 days."""
	require_staff()
	if not from_date and not to_date:
		saved = report_packs.resolve_filters(report)
		from_date, to_date = saved.get("from_date"), saved.get("to_date")
	return report_packs.run(report, from_date, to_date)


@frappe.whitelist(methods=["GET", "POST"])
def export(report: str, from_date: str | None = None, to_date: str | None = None) -> str:
	"""The same report as CSV text."""
	require_staff()
	return report_packs.export_csv(report, from_date, to_date)


@frappe.whitelist(methods=["POST"])
def save_filters(
	report: str, from_date: str | None = None, to_date: str | None = None, days: int = 0
) -> dict:
	"""Remember the period for this report: the last ``days`` days, or fixed dates."""
	require_staff()
	return report_packs.save_filters(report, from_date, to_date, days)


@frappe.whitelist(methods=["POST"])
def clear_filters(report: str) -> dict:
	require_staff()
	return report_packs.clear_filters(report)
