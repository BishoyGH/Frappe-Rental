"""Staff alert settings and the user's own alerts (T38)."""

import frappe
from frappe import _
from frappe.utils import cint

from frappe_rental.services import staff_alerts

LIMIT_FIELDS = ("escalate_after_hours",)


def _staff() -> None:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def get() -> dict:
	"""The rules in force, the events and roles they can use, and the caller's recent alerts."""
	_staff()
	return {
		"rules": staff_alerts.rules(),
		"events": list(staff_alerts.ALERT_EVENTS),
		"roles": frappe.get_all(
			"Role", filters={"name": ["like", "Rental %"]}, pluck="name", order_by="name"
		),
		"can_edit": bool(frappe.has_permission("Rental Settings", "write")),
		"alerts": staff_alerts.my_alerts(),
		"limits": {f: frappe.db.get_single_value("Rental Settings", f) for f in LIMIT_FIELDS},
	}


@frappe.whitelist(methods=["POST"])
def save_limits(escalate_after_hours: int = 0) -> dict:
	"""Alert escalation (F117)."""
	if not frappe.has_permission("Rental Settings", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	hours = cint(escalate_after_hours)
	if hours < 0:
		frappe.throw(_("Limits cannot be negative"))
	doc = frappe.get_doc("Rental Settings")
	doc.escalate_after_hours = hours
	doc.save()
	return {f: doc.get(f) for f in LIMIT_FIELDS}


@frappe.whitelist(methods=["POST"])
def save(rules: str | list) -> list[dict]:
	if not frappe.has_permission("Rental Settings", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return staff_alerts.save_rules(frappe.parse_json(rules))


@frappe.whitelist(methods=["POST"])
def mark_read(name: str) -> None:
	_staff()
	if frappe.db.get_value("Notification Log", name, "for_user") != frappe.session.user:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	frappe.db.set_value("Notification Log", name, "read", 1)


@frappe.whitelist(methods=["GET", "POST"])
def onboarding() -> dict:
	"""Setup checklist (Frappe Module Onboarding "Rental") for the staff app."""
	from frappe_rental.services import onboarding as svc

	_staff()
	return svc.status()
