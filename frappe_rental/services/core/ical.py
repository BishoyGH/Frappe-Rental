"""Calendar sync over iCal (F141): export a unit's busy time and import external calendars as blocks.

Export: each unit can have a secret token; ``feed`` returns an ``.ics`` of its busy windows (no customer data,
and blocks imported from iCal are left out so two systems never echo each other's events).
Import: ``sync`` fetches the unit's ``ical_import_url`` (https only, public hosts, size and time limits) and keeps
one Rental Block per external event UID: new events add a block, vanished events remove it. An event that
clashes with an existing booking is reported as a conflict and not imported. ``fetch`` is the seam tests replace.
"""

import hmac
import re
from datetime import datetime, timedelta

import frappe
import requests
from frappe import _
from frappe.utils import add_days, get_datetime, now_datetime

from frappe_rental.services.core import availability
from frappe_rental.services.operations import chat_webhooks

CACHE = "Rental Availability Cache"
MAX_BYTES = 1_000_000
MAX_EVENTS = 500
TIMEOUT_SECONDS = 15
PRODID = "-//Frappe Rental//EN"


def ensure_token(unit: str) -> str:
	token = frappe.db.get_value("Rental Unit", unit, "ical_token")
	if not token:
		token = frappe.generate_hash(length=32)
		frappe.db.set_value("Rental Unit", unit, "ical_token", token, update_modified=False)
	return token


def _stamp(value: datetime) -> str:
	return value.strftime("%Y%m%dT%H%M%S")


def feed(unit: str, token: str) -> str:
	"""The ``.ics`` text for ``unit``. Wrong unit or token is reported the same way."""
	saved = frappe.db.get_value("Rental Unit", unit, "ical_token") if isinstance(unit, str) else None
	if not saved or not isinstance(token, str) or not hmac.compare_digest(saved, token):
		frappe.throw(_("Calendar not found"), frappe.DoesNotExistError)
	imported = frappe.get_all(
		"Rental Block", filters={"rental_unit": unit, "external_uid": ["is", "set"]}, pluck="name"
	)
	rows = frappe.get_all(
		CACHE,
		filters={"rental_unit": unit, "busy_from": [">=", add_days(now_datetime(), -1)]},
		fields=["name", "busy_from", "busy_to", "source_doctype", "source_name"],
		order_by="busy_from",
		limit=MAX_EVENTS,
	)
	lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODID}", "CALSCALE:GREGORIAN"]
	for row in rows:
		if row.source_doctype == "Rental Block" and row.source_name in imported:
			continue
		end = get_datetime(row.busy_to) if row.busy_to else get_datetime(row.busy_from) + timedelta(days=365)
		lines += [
			"BEGIN:VEVENT",
			f"UID:{row.name}@frappe-rental",
			f"DTSTAMP:{_stamp(now_datetime())}Z",
			f"DTSTART:{_stamp(get_datetime(row.busy_from))}",
			f"DTEND:{_stamp(end)}",
			"SUMMARY:Unavailable",
			"END:VEVENT",
		]
	lines.append("END:VCALENDAR")
	return "\r\n".join(lines) + "\r\n"


def _when(value: str) -> datetime | None:
	value = value.strip().rstrip("Z")
	for fmt in ("%Y%m%dT%H%M%S", "%Y%m%d"):
		try:
			return datetime.strptime(value, fmt)
		except ValueError:
			continue
	return None


def parse(text: str) -> list[dict]:
	"""Events (uid, start, end) of an iCal text. Unreadable events are skipped."""
	text = re.sub(r"\r?\n[ \t]", "", text or "")  # unfold long lines
	events, current = [], None
	for line in text.splitlines():
		name, _sep, value = line.partition(":")
		key = name.split(";")[0].upper()
		if key == "BEGIN" and value.strip().upper() == "VEVENT":
			current = {}
		elif key == "END" and value.strip().upper() == "VEVENT":
			if current and current.get("uid") and current.get("start") and current.get("end"):
				if current["end"] > current["start"]:
					events.append(current)
			current = None
		elif current is not None and key in ("UID", "DTSTART", "DTEND"):
			if key == "UID":
				current["uid"] = value.strip()[:140]
			else:
				current["start" if key == "DTSTART" else "end"] = _when(value)
	return events[:MAX_EVENTS]


def fetch(url: str) -> str:
	response = requests.get(chat_webhooks.validate_url(url), timeout=TIMEOUT_SECONDS, stream=True)
	response.raise_for_status()
	body = response.raw.read(MAX_BYTES + 1, decode_content=True)
	if len(body) > MAX_BYTES:
		frappe.throw(_("The calendar feed is too large"))
	return body.decode("utf-8", errors="replace")


def sync(unit: str, text: str | None = None) -> dict:
	"""Import the unit's external calendar. ``text`` lets callers and tests supply the feed."""
	url = frappe.db.get_value("Rental Unit", unit, "ical_import_url")
	if text is None:
		if not url:
			frappe.throw(_("This unit has no import URL"))
		text = fetch(url)
	now = now_datetime()
	wanted = {e["uid"]: e for e in parse(text) if e["end"] > now}
	have = {
		b.external_uid: b.name
		for b in frappe.get_all(
			"Rental Block",
			filters={"rental_unit": unit, "external_uid": ["is", "set"]},
			fields=["name", "external_uid"],
		)
	}
	out = {"added": [], "removed": [], "conflicts": []}
	for uid, name in have.items():
		if uid not in wanted:
			frappe.delete_doc(
				"Rental Block", name, force=True, ignore_permissions=True
			)  # our own imported block
			out["removed"].append(uid)
	for uid, event in wanted.items():
		if uid in have:
			continue
		if not availability.is_available(unit, event["start"], event["end"]):
			out["conflicts"].append({"uid": uid, "from": event["start"], "to": event["end"]})
			continue
		block = frappe.get_doc(
			{
				"doctype": "Rental Block",
				"rental_unit": unit,
				"reason": "Other",
				"from_datetime": event["start"],
				"to_datetime": event["end"],
				"external_uid": uid,
				"notes": _("Imported from calendar feed"),
			}
		)
		block.flags.ignore_permissions = True  # system import of a calendar staff configured
		block.insert()
		out["added"].append(uid)
	return out


def sync_all() -> int:
	"""Hourly job: sync every unit with an import URL. One bad feed never stops the rest."""
	done = 0
	for unit in frappe.get_all("Rental Unit", filters={"ical_import_url": ["is", "set"]}, pluck="name"):
		try:
			sync(unit)
			done += 1
		except Exception:
			frappe.log_error(title=f"iCal sync failed for {unit}")
	return done
