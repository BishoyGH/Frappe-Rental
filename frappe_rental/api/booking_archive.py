"""Staff API for the booking archive (F183). Rental Admins and System Managers only."""

import frappe

from frappe_rental.permissions import require_admin
from frappe_rental.services.core import booking_archive


@frappe.whitelist(methods=["GET", "POST"])
def archive_list(search: str | None = None, start: int = 0, page_length: int = 20) -> dict:
	require_admin()
	return booking_archive.listing(search, start, page_length)


@frappe.whitelist(methods=["GET", "POST"])
def archive_get(name: str) -> dict:
	require_admin()
	return booking_archive.get(name)


@frappe.whitelist(methods=["GET", "POST"])
def archive_preview(days: int) -> dict:
	require_admin()
	return booking_archive.preview(int(days))


@frappe.whitelist(methods=["POST"])
def archive_run_now(days: int | None = None) -> dict:
	require_admin()
	return booking_archive.run_now(int(days) if days is not None else None)


@frappe.whitelist(methods=["POST"])
def archive_restore(name: str) -> dict:
	require_admin()
	return booking_archive.restore(name)
