"""Email template editor endpoints (F114)."""

import frappe

from frappe_rental.services import template_editor as te


@frappe.whitelist(methods=["GET", "POST"])
def list_templates() -> list[dict]:
	return te.listing()


@frappe.whitelist(methods=["GET", "POST"])
def get_template(name: str) -> dict:
	return te.detail(name)


@frappe.whitelist(methods=["POST"])
def preview_template(name: str, subject: str, message: str) -> dict:
	return te.render(subject, message, name)


@frappe.whitelist(methods=["POST"])
def save_template(name: str, subject: str, message: str, enabled: int | None = None) -> dict:
	return te.save(name, subject, message, enabled)


@frappe.whitelist(methods=["POST"])
def send_test(name: str, subject: str, message: str) -> dict:
	return te.test_send(name, subject, message)
