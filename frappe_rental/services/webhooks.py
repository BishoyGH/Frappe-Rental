"""Outgoing webhooks with signed payloads, a delivery log and retry (F146, F147).

Admins register endpoints as Rental Webhook rows: an https URL, an optional list of events (empty = all) and a
secret. Every rental event (``events.emit``) creates one Rental Webhook Delivery per matching endpoint and posts
it after the transaction commits. The body is ``{"id", "event", "created", "data"}`` where ``data`` is the
documented event payload (docs/EVENTS.md). Each request carries:

- ``X-Rental-Event``, ``X-Rental-Delivery`` (the delivery id, stable across retries, use it to deduplicate),
- ``X-Rental-Timestamp`` (unix seconds) and ``X-Rental-Signature`` = ``sha256=`` + HMAC-SHA256 of
  ``"<timestamp>.<raw body>"`` with the endpoint secret. Zapier, n8n or any receiver recomputes it with
  ``verify`` or in their own code; reject timestamps older than a few minutes.

A non-2xx answer or a network error marks the delivery Failed; staff retry it from the app, and the hourly job
retries failed deliveries up to ``MAX_ATTEMPTS`` times. URLs follow the same rules as chat webhooks (https,
public host, no redirects followed). A failing endpoint never breaks the business action that raised the event.
"""

import hashlib
import hmac
import json
import time

import frappe
import requests
from frappe import _
from frappe.utils import cint, now_datetime

from frappe_rental.services import chat_webhooks, events

HOOK, DELIVERY = "Rental Webhook", "Rental Webhook Delivery"
MAX_ATTEMPTS = 5
TIMEOUT_SECONDS = 10
ROLES = {"Rental Admin", "System Manager"}


def check_permission() -> None:
	if not ROLES & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def sign(secret: str, timestamp: int | str, body: str) -> str:
	digest = hmac.new((secret or "").encode(), f"{timestamp}.{body}".encode(), hashlib.sha256).hexdigest()
	return f"sha256={digest}"


def verify(secret: str, timestamp: int | str, body: str, signature: str, tolerance: int = 300) -> bool:
	"""What a receiver does: constant-time compare, and refuse old timestamps (replay)."""
	if abs(time.time() - cint(timestamp)) > tolerance:
		return False
	return hmac.compare_digest(sign(secret, timestamp, body), signature or "")


def catalogue() -> list[dict]:
	"""The events a webhook can listen to, with the payload keys each one carries (F146)."""
	base = ["event", "doctype", "name", "customer", "status", "at"]
	extra = {
		"booking": ["from_datetime", "to_datetime", "rental_type", "currency", "grand_total", "items"],
		"invoice": ["grand_total", "currency", "due_date"],
	}
	out = []
	for event in events.EVENTS:
		kind = "booking" if event.startswith(("booking_", "hold_", "pre_arrival", "returned")) else None
		kind = "invoice" if event in ("invoice_created", "payment_reminder") else kind
		out.append({"event": event, "payload_keys": base + extra.get(kind, [])})
	return out


def _subscribed(hook: dict, event: str) -> bool:
	listed = {e.strip() for e in (hook.get("events") or "").replace("\n", ",").split(",") if e.strip()}
	return not listed or event in listed


def validate(doc, method=None) -> None:
	"""Rental Webhook validate hook: https public URL, known event names."""
	doc.url = chat_webhooks.validate_url(doc.url)
	known = set(events.EVENTS)
	bad = [
		e.strip() for e in (doc.events or "").replace("\n", ",").split(",") if e.strip() not in known | {""}
	]
	if bad:
		frappe.throw(_("Unknown events: {0}").format(", ".join(bad)))


def dispatch(log) -> None:
	"""Called by ``events.emit``: queue one delivery per matching endpoint."""
	hooks = frappe.get_all(HOOK, filters={"enabled": 1}, fields=["name", "events"])
	for hook in hooks:
		if not _subscribed(hook, log.event):
			continue
		delivery = frappe.get_doc(
			{
				"doctype": DELIVERY,
				"rental_webhook": hook.name,
				"event": log.event,
				"event_log": log.name,
				"status": "Pending",
				"payload": log.payload,
			}
		)
		delivery.flags.ignore_permissions = True  # system record, written by the event pipeline
		delivery.insert()
		if frappe.flags.in_test:
			send(delivery.name)
		else:
			frappe.enqueue(send, delivery=delivery.name, enqueue_after_commit=True, queue="short")


def _body(delivery) -> str:
	try:
		data = json.loads(delivery.payload or "{}")
	except ValueError:
		data = {}
	return json.dumps(
		{"id": delivery.name, "event": delivery.event, "created": str(delivery.creation), "data": data},
		separators=(",", ":"),
		default=str,
	)


def _post(url: str, body: str, headers: dict):
	return requests.post(url, data=body, headers=headers, timeout=TIMEOUT_SECONDS, allow_redirects=False)


def send(delivery: str) -> str:
	"""Post one delivery. Safe to call again: a Delivered row is left alone. Returns the new status."""
	doc = frappe.get_doc(DELIVERY, delivery)
	if doc.status == "Delivered":
		return "Delivered"
	hook = frappe.get_doc(HOOK, doc.rental_webhook)
	body = _body(doc)
	stamp = int(time.time())
	headers = {
		"Content-Type": "application/json",
		"User-Agent": "frappe-rental-webhook",
		"X-Rental-Event": doc.event,
		"X-Rental-Delivery": doc.name,
		"X-Rental-Timestamp": str(stamp),
		"X-Rental-Signature": sign(hook.get_password("secret", raise_exception=False) or "", stamp, body),
	}
	code, error = 0, None
	try:
		response = _post(chat_webhooks.validate_url(hook.url), body, headers)
		code = response.status_code
		if not 200 <= code < 300:
			error = f"HTTP {code}"
	except Exception as e:
		error = str(e)[:300]
	status = "Failed" if error else "Delivered"
	doc.db_set({"status": status, "attempts": cint(doc.attempts) + 1, "response_code": code, "error": error})
	hook.db_set("last_status", f"{status} {now_datetime():%Y-%m-%d %H:%M}")
	return status


def ping(webhook: str) -> dict:
	"""Send a ``ping`` delivery to one endpoint so the receiver can check its signature code."""
	check_permission()
	hook = frappe.get_doc(HOOK, webhook)
	delivery = frappe.get_doc(
		{
			"doctype": DELIVERY,
			"rental_webhook": hook.name,
			"event": "ping",
			"status": "Pending",
			"payload": json.dumps({"event": "ping", "at": str(now_datetime())}),
		}
	)
	delivery.flags.ignore_permissions = True  # admin-only action, role checked above
	delivery.insert()
	return {"name": delivery.name, "status": send(delivery.name)}


def retry(delivery: str) -> dict:
	check_permission()
	doc = frappe.get_doc(DELIVERY, delivery)
	if doc.status != "Failed":
		frappe.throw(_("Only failed deliveries are retried"))
	return {"name": doc.name, "status": send(doc.name)}


def retry_failed() -> int:
	"""Hourly: retry failed deliveries that have attempts left. Returns how many went out."""
	names = frappe.get_all(
		DELIVERY,
		filters={"status": "Failed", "attempts": ["<", MAX_ATTEMPTS]},
		pluck="name",
		order_by="modified asc",
		limit=100,
	)
	return sum(1 for n in names if send(n) == "Delivered")


def endpoints() -> list[dict]:
	check_permission()
	return frappe.get_all(
		HOOK, fields=["name", "title", "url", "enabled", "events", "last_status"], order_by="creation"
	)


def deliveries(webhook: str | None = None, status: str | None = None, limit: int = 100) -> list[dict]:
	check_permission()
	filters = {}
	if webhook:
		filters["rental_webhook"] = webhook
	if status:
		filters["status"] = status
	return frappe.get_all(
		DELIVERY,
		filters=filters,
		fields=[
			"name",
			"rental_webhook",
			"event",
			"status",
			"attempts",
			"response_code",
			"error",
			"creation",
		],
		order_by="creation desc",
		limit=min(cint(limit) or 100, 500),
	)


def create(title: str, url: str, events: str | None = None, secret: str | None = None) -> dict:
	"""Add an endpoint from the staff app. The secret is write-only: it is never sent back."""
	check_permission()
	if not (title or "").strip():
		frappe.throw(_("Give the endpoint a name"))
	doc = frappe.get_doc(
		{
			"doctype": HOOK,
			"title": title.strip(),
			"url": url,
			"events": events or None,
			"secret": secret or None,
			"enabled": 1,
		}
	)
	doc.insert()
	return {"name": doc.name}


def set_enabled(name: str, enabled: bool) -> dict:
	check_permission()
	doc = frappe.get_doc(HOOK, name)
	doc.enabled = 1 if enabled else 0
	doc.save()
	return {"name": doc.name, "enabled": doc.enabled}
