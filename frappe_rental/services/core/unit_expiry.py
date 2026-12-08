"""Warranty, service contract, insurance and registration expiry on units (F223, F229).

The daily ``check`` fires ``unit_document_expiring`` once per unit, document and expiry date for every active unit
whose date falls within the warning window (or has already passed). Staff alerts and Notifications come from the
event as usual; changing a date fires a new event for the new date.
"""

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now_datetime

from frappe_rental.services.operations import events

DOCUMENTS = (
	("warranty_expiry", _("Warranty")),
	("service_contract_expiry", _("Service contract")),
	("insurance_expiry", _("Insurance")),
	("registration_expiry", _("Registration")),
)
WARNING_DAYS = 30


def due(today=None, days: int = WARNING_DAYS) -> list[dict]:
	"""Every document date on a non-retired unit that is within ``days`` of today or already past."""
	limit = add_days(getdate(today or now_datetime()), days)
	fields = [f for f, _label in DOCUMENTS]
	units = frappe.get_all(
		"Rental Unit",
		filters={"status": ["!=", "Retired"], "is_group": 0},
		fields=["name", "unit_name", *fields],
	)
	rows = []
	for u in units:
		for field, label in DOCUMENTS:
			value = u.get(field)
			if value and getdate(value) <= limit:
				rows.append({"unit": u.name, "document": field, "label": label, "expires_on": value})
	return sorted(rows, key=lambda r: str(r["expires_on"]))


def check(today=None, days: int = WARNING_DAYS) -> int:
	"""Scheduler (daily). Returns how many new events fired."""
	fired = 0
	for row in due(today, days):
		doc = frappe.get_doc("Rental Unit", row["unit"])
		extra = {"document": row["document"], "expires_on": row["expires_on"]}
		if events.emit(
			"unit_document_expiring", doc, key=f"{row['document']}:{row['expires_on']}", extra=extra
		):
			fired += 1
	return fired
