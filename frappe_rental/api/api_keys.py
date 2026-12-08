"""Staff API for API keys, usage and secret rotation (F148, F178). Rental Admins and System Managers only."""

import frappe

from frappe_rental.permissions import require_admin
from frappe_rental.services.setup import api_keys, secret_rotation


@frappe.whitelist(methods=["GET", "POST"])
def key_list() -> dict:
	require_admin()
	return {"keys": api_keys.keys(), "scopes": api_keys.SCOPES}


@frappe.whitelist(methods=["POST"])
def save_key(
	title: str, user: str, scopes: str | list, expires_on: str | None = None, rate_limit: int = 60
) -> dict:
	require_admin()
	return api_keys.create(title, user, scopes, expires_on, rate_limit)


@frappe.whitelist(methods=["POST"])
def rotate_key(name: str) -> dict:
	require_admin()
	return api_keys.rotate(name)


@frappe.whitelist(methods=["POST"])
def set_key_enabled(name: str, enabled: int | bool) -> dict:
	require_admin()
	return api_keys.set_enabled(name, bool(int(enabled)))


@frappe.whitelist(methods=["GET", "POST"])
def key_usage(name: str, days: int = 30) -> list[dict]:
	api_keys.check_permission()
	return api_keys.usage(name, int(days))


@frappe.whitelist(methods=["GET", "POST"])
def secret_status() -> list[dict]:
	require_admin()
	return secret_rotation.status()


@frappe.whitelist(methods=["POST"])
def mark_secret_rotated(field: str, note: str | None = None) -> dict:
	require_admin()
	return secret_rotation.mark_rotated(field, note)


@frappe.whitelist(methods=["POST"])
def rotate_webhook_secret(name: str) -> dict:
	require_admin()
	return secret_rotation.rotate_webhook_secret(name)
