"""Outgoing webhooks on the native Frappe Webhook: endpoints, event catalogue and delivery log (F146, F147, A009)."""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services.operations import webhooks


@frappe.whitelist(methods=["GET", "POST"])
def webhook_list() -> dict:
	require_staff()
	return {"endpoints": webhooks.endpoints(), "catalogue": webhooks.catalogue()}


@frappe.whitelist(methods=["GET", "POST"])
def delivery_list(webhook: str | None = None, status: str | None = None) -> list[dict]:
	require_staff()
	return webhooks.deliveries(webhook, status)


@frappe.whitelist(methods=["POST"])
def save_webhook(url: str, events: str | None = None, secret: str | None = None) -> dict:
	require_staff()
	return webhooks.create(url, events, secret)


@frappe.whitelist(methods=["POST"])
def set_webhook_enabled(name: str, enabled: int | bool) -> dict:
	require_staff()
	return webhooks.set_enabled(name, bool(int(enabled)))
