"""Quiet hours and per-customer rate limits for outbound customer messages (F121).

Rental Settings holds the quiet window (it may cross midnight) and a messages-per-customer-per-hour cap.
A message that cannot go now is parked in the cache and re-dispatched by the hourly ``release_deferred`` job
once the window is over and the customer is under the cap. Only WhatsApp goes through here; email follows
Frappe's own Notification and Email Queue settings.
"""

import json

import frappe
from frappe.utils import get_time, now_datetime

PARKED = "rental_deferred_messages"
MAX_PARKED = 1000


def _times():
	start, end = (
		frappe.db.get_single_value("Rental Settings", f) for f in ("quiet_hours_start", "quiet_hours_end")
	)
	return (get_time(start), get_time(end)) if start and end else None


def in_quiet_hours(now=None) -> bool:
	window = _times()
	if not window or window[0] == window[1]:
		return False
	start, end = window
	current = (now or now_datetime()).time()
	if start < end:
		return start <= current < end
	return current >= start or current < end  # crosses midnight


def _bucket(customer: str, now) -> str:
	return frappe.cache.make_key(f"rental_outbound|{customer}|{now:%Y%m%d%H}")


def _limit() -> int:
	return int(frappe.db.get_single_value("Rental Settings", "outbound_limit_per_hour") or 0)


def reason_to_wait(customer: str | None, now=None) -> str | None:
	"""``"quiet"``, ``"rate"`` or None. Does not count the message; call ``record`` after sending."""
	now = now or now_datetime()
	if in_quiet_hours(now):
		return "quiet"
	limit = _limit()
	if limit and customer and int(frappe.cache.get(_bucket(customer, now)) or 0) >= limit:
		return "rate"
	return None


def record(customer: str | None, now=None) -> None:
	if not (customer and _limit()):
		return
	now = now or now_datetime()
	key = _bucket(customer, now)
	frappe.cache.setex(key, 2 * 3600, int(frappe.cache.get(key) or 0) + 1)


def park(log_name: str) -> None:
	names = json.loads(frappe.cache.get_value(PARKED) or "[]")
	if log_name not in names and len(names) < MAX_PARKED:
		names.append(log_name)
		frappe.cache.set_value(PARKED, json.dumps(names))


def parked() -> list[str]:
	return json.loads(frappe.cache.get_value(PARKED) or "[]")


def release_deferred(now=None) -> int:
	"""Hourly: re-dispatch parked messages that may go now. Returns how many were handed on."""
	from frappe_rental.services import whatsapp

	names = parked()
	if not names:
		return 0
	frappe.cache.set_value(PARKED, "[]")
	sent = 0
	for name in names:
		if not frappe.db.exists("Rental Event Log", name):
			continue
		log = frappe.get_doc("Rental Event Log", name)
		if whatsapp.dispatch(log):  # parks it again if it still has to wait
			sent += 1
	return sent
