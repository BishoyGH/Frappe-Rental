"""Slack and Teams notifications for key events (F118).

One incoming-webhook URL in Rental Settings receives ``{"text": ...}`` for each chosen event. Slack and
Teams both accept that body. Delivery runs on the queue after the transaction commits, and a failed post is
logged and never breaks the business action that raised the event. Events fire once (``events.emit``), so a
rerun does not post twice. Only https URLs to public hosts are accepted.
"""

import ipaddress
import re
from urllib.parse import urlparse

import frappe
import requests
from frappe import _

from frappe_rental.services.core import staff_alerts

TIMEOUT_SECONDS = 10


def validate_url(url: str) -> str:
	url = (url or "").strip()
	parsed = urlparse(url)
	host = (parsed.hostname or "").lower()
	if parsed.scheme != "https" or not host:
		frappe.throw(_("The webhook URL must start with https://"))
	if host == "localhost" or host.endswith((".local", ".internal")):
		frappe.throw(_("The webhook URL must point to a public host"))
	try:
		ip = ipaddress.ip_address(host)
	except ValueError:
		return url
	if not ip.is_global:
		frappe.throw(_("The webhook URL must point to a public host"))
	return url


def configured() -> tuple[str | None, set[str]]:
	url = frappe.db.get_single_value("Rental Settings", "chat_webhook_url")
	raw = frappe.db.get_single_value("Rental Settings", "chat_webhook_events") or ""
	events = {e for e in re.split(r"[,\s]+", raw.strip()) if e}
	return (url or None), (events or set(staff_alerts.ALERT_EVENTS))


def message(log) -> str:
	try:
		head = staff_alerts.subject(log.event, log)
	except KeyError:
		head = f"{log.event.replace('_', ' ').capitalize()}: {log.reference_name}"
	link = frappe.utils.get_url_to_form(log.reference_doctype, log.reference_name)
	return f"{head}\n{link}"


def _post(url: str, body: dict) -> None:
	requests.post(url, json=body, timeout=TIMEOUT_SECONDS).raise_for_status()


def deliver(url: str, text: str) -> bool:
	try:
		_post(validate_url(url), {"text": text})
		return True
	except Exception:
		frappe.log_error(title="Rental chat webhook failed")
		return False


def dispatch(log) -> None:
	url, events = configured()
	if not url or log.event not in events:
		return
	text = message(log)
	if frappe.flags.in_test:
		deliver(url, text)
	else:
		frappe.enqueue(deliver, url=url, text=text, enqueue_after_commit=True, queue="short")
