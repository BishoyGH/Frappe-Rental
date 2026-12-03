"""Health check (F186) and setup health (F218).

``status`` is what the public ``/api/method/frappe_rental.api.health.check`` returns: only ok or degraded per
component, no configuration or counts, so it is safe for an uptime monitor. ``setup_issues`` lists missing
configuration for staff, each with the DocType or setting to fix.
"""

import frappe
from frappe import _

SETTINGS = (
	("default_company", _("Default company")),
	("default_price_list", _("Default price list")),
	("rental_income_account", _("Rental income account")),
	("deposit_liability_account", _("Deposit liability account")),
)
RECORDS = (
	("Rental Type", _("Add a rental type")),
	("Rental Rate Card", _("Add a rate card")),
	("Rental Item", _("Add a rental item")),
	("Rental Unit", _("Add a rental unit")),
)


def status() -> dict:
	checks = {"database": _database(), "cache": _cache()}
	return {"status": "ok" if all(v == "ok" for v in checks.values()) else "degraded", **checks}


def _database() -> str:
	try:
		frappe.db.sql("select 1")
		return "ok"
	except Exception:
		return "down"


def _cache() -> str:
	try:
		frappe.cache.set_value("rental_health", "1", expires_in_sec=60)
		return "ok" if frappe.cache.get_value("rental_health") == "1" else "down"
	except Exception:
		return "down"


def setup_issues() -> list[dict]:
	issues = []
	for field, label in SETTINGS:
		if not frappe.db.get_single_value("Rental Settings", field):
			issues.append({"kind": "setting", "target": field, "message": _("{0} is not set").format(label)})
	for doctype, message in RECORDS:
		if not frappe.db.exists(doctype, {}):
			issues.append({"kind": "record", "target": doctype, "message": message})
	return issues
