"""Scheduled report endpoints (F132)."""

import frappe
from frappe import _

from frappe_rental.services import scheduled_reports as sr


def _can(ptype: str, name: str | None = None):
	if not frappe.has_permission(sr.DOCTYPE, ptype, name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def list_schedules() -> dict:
	_can("read")
	return {
		"rows": frappe.get_list(
			sr.DOCTYPE,
			fields=[
				"name",
				"title",
				"enabled",
				"frequency",
				"report_format",
				"recipients",
				"definition",
				"last_sent_on",
				"last_error",
			],
			order_by="title asc",
		),
		"can_edit": bool(frappe.has_permission(sr.DOCTYPE, "create")),
	}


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
	doc = frappe.get_doc(
		{
			"doctype": sr.DOCTYPE,
			"title": title,
			"definition": definition,
			"recipients": recipients,
			"frequency": frequency,
			"report_format": report_format,
			"enabled": 1 if int(enabled) else 0,
		}
	)
	doc.insert()
	return {"name": doc.name}


@frappe.whitelist(methods=["POST"])
def toggle_schedule(name: str, enabled: int) -> dict:
	_can("write", name)
	flag = 1 if int(enabled) else 0
	frappe.db.set_value(sr.DOCTYPE, name, "enabled", flag)
	return {"name": name, "enabled": flag}


@frappe.whitelist(methods=["POST"])
def delete_schedule(name: str) -> dict:
	_can("delete", name)
	frappe.delete_doc(sr.DOCTYPE, name)
	return {"name": name}


@frappe.whitelist(methods=["POST"])
def send_now(name: str) -> dict:
	_can("write", name)
	return sr.send(name)
