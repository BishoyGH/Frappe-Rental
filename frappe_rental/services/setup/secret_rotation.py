"""Secrets rotation helper (F178): when was each stored secret last changed, and what is due.

Every Password field of Rental Settings (keys and signing secrets), every webhook secret
and every API key is a secret with an age. Saving Rental Settings with a new value in a Password field records
a rotation (Rental Secret Rotation: who, when). ``status`` lists them with their age; one that is older than
Rental Settings ``secret_max_age_days`` (0 turns this off) is due, and the daily ``remind`` job tells every
Rental Admin once a week. A key issued elsewhere is rotated there: paste the new key
into Rental Settings and the rotation is recorded. For secrets this app owns the helper generates the
replacement: ``rotate_webhook_secret`` and ``api_keys.rotate``.

Nothing here reads or returns a secret value, only whether one is set.
"""

import secrets

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, get_datetime, now_datetime, nowdate
from frappe.utils.password import get_decrypted_password

from frappe_rental.services.core import staff_alerts
from frappe_rental.services.setup import api_keys

LOG, SETTINGS = "Rental Secret Rotation", "Rental Settings"
REMIND_EVERY_DAYS = 7


def _fields() -> list[dict]:
	return [
		{"fieldname": df.fieldname, "label": df.label}
		for df in frappe.get_meta(SETTINGS).fields
		if df.fieldtype == "Password"
	]


def _is_set(field: str) -> bool:
	return bool(get_decrypted_password(SETTINGS, SETTINGS, field, raise_exception=False))


def _last(field: str) -> str | None:
	rows = frappe.get_all(
		LOG, filters={"field": field}, fields=["rotated_on"], order_by="rotated_on desc", limit=1
	)
	return rows[0].rotated_on if rows else None


def record(field: str, note: str | None = None) -> None:
	frappe.get_doc(
		{
			"doctype": LOG,
			"field": field,
			"rotated_on": now_datetime(),
			"rotated_by": frappe.session.user,
			"note": note,
		}
	).insert(
		ignore_permissions=True
	)  # audit row written by the system on behalf of whoever saved the settings


def settings_validate(doc, method=None) -> None:
	"""Rental Settings validate: a Password field holding something other than the mask was changed."""
	changed = []
	for f in _fields():
		value = doc.get(f["fieldname"]) or ""
		if value and set(value) != {"*"}:
			changed.append(f["fieldname"])
	doc.flags.rental_rotated = changed


def settings_on_update(doc, method=None) -> None:
	for field in getattr(doc.flags, "rental_rotated", []) or []:
		record(field, _("Saved in Rental Settings"))


def mark_rotated(field: str, note: str | None = None) -> dict:
	"""For a key changed somewhere else (for example the issuer's dashboard shows a new key at once)."""
	api_keys.check_permission()
	if field not in {f["fieldname"] for f in _fields()}:
		frappe.throw(_("Unknown secret"))
	record(field, note)
	return {"field": field}


def _age(since) -> int | None:
	return date_diff(nowdate(), get_datetime(since).date()) if since else None


def status() -> list[dict]:
	"""One row per secret: kind, name, whether it is set, last rotation, age in days, due."""
	api_keys.check_permission()
	limit = cint(frappe.db.get_single_value(SETTINGS, "secret_max_age_days"))
	out = []
	for f in _fields():
		if not _is_set(f["fieldname"]):
			continue
		since = _last(f["fieldname"])
		out.append({"kind": "Settings", "id": f["fieldname"], "label": f["label"], "since": since})
	for row in frappe.get_all(
		"Webhook",
		filters={"webhook_doctype": "Rental Event Log"},
		fields=["name", "request_url", "modified", "creation"],
	):
		out.append(
			{
				"kind": "Webhook",
				"id": row.name,
				"label": row.request_url,
				"since": row.modified or row.creation,
			}
		)
	for row in frappe.get_all(
		"Rental API Key", fields=["name", "title", "rotated_on", "creation"], filters={"enabled": 1}
	):
		out.append(
			{"kind": "API key", "id": row.name, "label": row.title, "since": row.rotated_on or row.creation}
		)
	for r in out:
		r["age_days"] = _age(r["since"])
		r["due"] = bool(limit) and (r["age_days"] is None or r["age_days"] >= limit)
	return out


def rotate_webhook_secret(name: str) -> dict:
	"""New signing secret for a webhook. Returned once: give it to the receiver."""
	api_keys.check_permission()
	doc = frappe.get_doc("Webhook", name)
	if doc.webhook_doctype != "Rental Event Log":
		frappe.throw(_("Not a rental webhook"), frappe.PermissionError)
	secret = secrets.token_urlsafe(32)
	doc.webhook_secret = secret
	doc.save()
	return {"name": name, "secret": secret}


def remind(today=None) -> int:
	"""Scheduler (daily): tell Rental Admins about due secrets, at most once a week. Returns secrets reported."""
	limit = cint(frappe.db.get_single_value(SETTINGS, "secret_max_age_days"))
	if not limit:
		return 0
	due = [r for r in status() if r["due"]]  # the scheduler runs as Administrator
	if not due:
		return 0
	text = _("{0} secret(s) are older than {1} days and should be rotated: {2}").format(
		len(due), limit, ", ".join(r["label"] or r["id"] for r in due[:5])
	)
	since = add_days(today or nowdate(), -REMIND_EVERY_DAYS)
	for user in staff_alerts.users_with_role("Rental Admin"):
		if frappe.db.exists(
			"Notification Log",
			{"for_user": user, "subject": ["like", "%should be rotated%"], "creation": [">=", since]},
		):
			continue
		alert = frappe.get_doc(
			{"doctype": "Notification Log", "for_user": user, "type": "Alert", "subject": text}
		)
		alert.flags.ignore_permissions = True  # system reminder addressed to Rental Admins
		alert.insert()
	return len(due)
