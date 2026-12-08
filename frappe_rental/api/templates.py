"""Email template editor endpoints (F114)."""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services.setup import template_editor as te


@frappe.whitelist(methods=["GET", "POST"])
def list_templates() -> list[dict]:
	require_staff()
	return te.listing()


@frappe.whitelist(methods=["GET", "POST"])
def get_template(name: str) -> dict:
	require_staff()
	return te.detail(name)


@frappe.whitelist(methods=["POST"])
def preview_template(name: str, subject: str, message: str) -> dict:
	require_staff()
	return te.render(subject, message, name)


@frappe.whitelist(methods=["POST"])
def save_template(name: str, subject: str, message: str, enabled: int | None = None) -> dict:
	require_staff()
	return te.save(name, subject, message, enabled)


@frappe.whitelist(methods=["POST"])
def send_test(name: str, subject: str, message: str) -> dict:
	require_staff()
	return te.test_send(name, subject, message)
