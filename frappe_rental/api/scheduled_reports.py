"""Scheduled report endpoints (F132) over the native Auto Email Report (A010)."""

import frappe
from frappe import _

from frappe_rental.services.operations import scheduled_reports as sr


def _can(ptype: str, name: str | None = None):
	if not frappe.has_permission(sr.DOCTYPE, ptype, name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def list_schedules() -> dict:
	_can("read")
	return {"rows": sr.rows(), "can_edit": bool(frappe.has_permission(sr.DOCTYPE, "create"))}


@frappe.whitelist(methods=["POST"])
def save_schedule(
	title: str,
	definition: str,
	recipients: str,
	frequency: str = "Weekly",
	report_format: str = "CSV",
	enabled: int = 1,
) -> dict:
	_can("create")
	doc = sr.create(title, definition, recipients, frequency, report_format, enabled)
	return {"name": doc.name}


def _own(name: str, ptype: str):
	_can(ptype, name)
	if frappe.db.get_value(sr.DOCTYPE, name, "report") != sr.REPORT:
		frappe.throw(_("Not a rental report schedule"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
def toggle_schedule(name: str, enabled: int) -> dict:
	_own(name, "write")
	flag = 1 if int(enabled) else 0
	frappe.db.set_value(sr.DOCTYPE, name, "enabled", flag)
	return {"name": name, "enabled": flag}


@frappe.whitelist(methods=["POST"])
def delete_schedule(name: str) -> dict:
	_own(name, "delete")
	frappe.delete_doc(sr.DOCTYPE, name)
	return {"name": name}


@frappe.whitelist(methods=["POST"])
def send_now(name: str) -> dict:
	_own(name, "write")
	return sr.send(name)
