"""Outgoing webhooks on the native Frappe Webhook (F146, F147; A009 replaced Rental Webhook and its delivery log).

A rental webhook is a Frappe Webhook on **Rental Event Log**, doc event ``after_insert``, so ``events.emit`` needs no
dispatch code. We add one custom field, ``rental_events`` (empty = all events), and a validate hook that:

- checks the URL (https, public host) and the event names,
- writes the Webhook's own ``condition`` from the event list and a JSON body template
  ``{"id", "event", "created", "data"}`` (``data`` is the documented event payload, website/src/content/docs/reference/events.md),
- turns on Frappe's signing when a secret is set (header ``X-Frappe-Webhook-Signature``, base64 HMAC-SHA256 of the body).

Frappe tries each request three times and keeps every try in **Webhook Request Log**, which the staff page shows.
A failing endpoint never breaks the business action that raised the event.
"""

import json

import frappe
from frappe import _

from frappe_rental.services._common import require_any_role
from frappe_rental.services.operations import chat_webhooks, events

HOOK = "Webhook"
LOG_DOCTYPE = "Rental Event Log"
REQUEST_LOG = "Webhook Request Log"
BODY = (
	'{"id": {{ doc.name | tojson }}, "event": {{ doc.event | tojson }}, '
	'"created": {{ doc.creation | string | tojson }}, "data": {{ doc.payload or "{}" }}}'
)
ROLES = {"Rental Admin", "System Manager"}


def check_permission() -> None:
	require_any_role(ROLES)


def is_rental(doc) -> bool:
	return doc.webhook_doctype == LOG_DOCTYPE


def event_list(text: str | None) -> list[str]:
	return [e.strip() for e in (text or "").replace("\n", ",").split(",") if e.strip()]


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


def validate(doc, method=None) -> None:
	"""Webhook validate hook: only webhooks on Rental Event Log are touched."""
	if not is_rental(doc):
		return
	doc.request_url = chat_webhooks.validate_url(doc.request_url)
	listed = event_list(doc.get("rental_events"))
	bad = sorted(set(listed) - set(events.EVENTS))
	if bad:
		frappe.throw(_("Unknown events: {0}").format(", ".join(bad)))
	doc.webhook_docevent = "after_insert"
	doc.request_method = "POST"
	doc.condition = f"doc.event in {json.dumps(listed)}" if listed else ""
	doc.request_structure = "JSON"
	doc.webhook_json = BODY
	doc.enable_security = 1 if doc.get_password("webhook_secret", raise_exception=False) else 0


def new_name() -> str:
	"""Webhook is named by prompt; ours get a readable unique name."""
	return f"Rental webhook {frappe.generate_hash(length=6)}"


def endpoints() -> list[dict]:
	check_permission()
	rows = frappe.get_all(
		HOOK,
		filters={"webhook_doctype": LOG_DOCTYPE},
		fields=["name", "request_url", "enabled", "rental_events", "creation"],
		order_by="creation",
	)
	out = []
	for r in rows:
		last = frappe.db.get_value(
			REQUEST_LOG, {"webhook": r.name}, ["creation", "error"], order_by="creation desc", as_dict=True
		)
		out.append(
			{
				"name": r.name,
				"title": r.request_url,
				"url": r.request_url,
				"enabled": r.enabled,
				"events": r.rental_events,
				"last_status": (f"{'Failed' if last.error else 'Delivered'} {last.creation:%Y-%m-%d %H:%M}")
				if last
				else "",
			}
		)
	return out


def deliveries(webhook: str | None = None, status: str | None = None, limit: int = 100) -> list[dict]:
	check_permission()
	names = frappe.get_all(HOOK, filters={"webhook_doctype": LOG_DOCTYPE}, pluck="name")
	if webhook:
		names = [n for n in names if n == webhook]
	if not names:
		return []
	filters = {"webhook": ["in", names]}
	if status == "Failed":
		filters["error"] = ["is", "set"]
	elif status == "Delivered":
		filters["error"] = ["is", "not set"]
	rows = frappe.get_all(
		REQUEST_LOG,
		filters=filters,
		fields=["name", "webhook", "reference_document", "error", "response", "creation"],
		order_by="creation desc",
		limit=min(frappe.utils.cint(limit) or 100, 500),
	)
	for r in rows:
		event = frappe.db.get_value(LOG_DOCTYPE, r.reference_document, "event")
		r.update({"event": event, "status": "Failed" if r.error else "Delivered", "attempts": 1})
		r["error"] = (r.error or "").strip().splitlines()[-1][:300] if r.error else None
		r.pop("response", None)
	return rows


def create(url: str, events_text: str | None = None, secret: str | None = None) -> dict:
	"""Add an endpoint from the staff app. The secret is write-only: it is never sent back."""
	check_permission()
	doc = frappe.get_doc(
		{
			"doctype": HOOK,
			"__newname": new_name(),
			"webhook_doctype": LOG_DOCTYPE,
			"webhook_docevent": "after_insert",
			"request_url": url,
			"rental_events": events_text or None,
			"webhook_secret": secret or None,
			"enabled": 1,
		}
	)
	doc.insert()
	return {"name": doc.name}


def set_enabled(name: str, enabled: bool) -> dict:
	check_permission()
	doc = frappe.get_doc(HOOK, name)
	if not is_rental(doc):
		frappe.throw(_("Not a rental webhook"), frappe.PermissionError)
	doc.enabled = 1 if enabled else 0
	doc.save()
	return {"name": doc.name, "enabled": doc.enabled}
