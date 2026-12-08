"""Staff schedule against handover load (F155)."""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services.operations import hr_load


@frappe.whitelist(methods=["GET", "POST"])
def staff_load(from_date: str | None = None, days: int = 14, company: str | None = None) -> dict:
	require_staff()
	return hr_load.schedule_vs_load(from_date, int(days or 14), company)
