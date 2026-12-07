"""Outgoing webhooks: endpoints, event catalogue, delivery log and retry (F146, F147)."""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services import webhooks


@frappe.whitelist(methods=["GET", "POST"])
def webhook_list() -> dict:
	require_staff()
	return {"endpoints": webhooks.endpoints(), "catalogue": webhooks.catalogue()}


@frappe.whitelist(methods=["GET", "POST"])
def delivery_list(webhook: str | None = None, status: str | None = None) -> list[dict]:
	require_staff()
	return webhooks.deliveries(webhook, status)


@frappe.whitelist(methods=["POST"])
def retry_delivery(name: str) -> dict:
	require_staff()
	return webhooks.retry(name)


@frappe.whitelist(methods=["POST"])
def ping_webhook(name: str) -> dict:
	require_staff()
	return webhooks.ping(name)


@frappe.whitelist(methods=["POST"])
def save_webhook(title: str, url: str, events: str | None = None, secret: str | None = None) -> dict:
	require_staff()
	return webhooks.create(title, url, events, secret)


@frappe.whitelist(methods=["POST"])
def set_webhook_enabled(name: str, enabled: int | bool) -> dict:
	require_staff()
	return webhooks.set_enabled(name, bool(int(enabled)))
