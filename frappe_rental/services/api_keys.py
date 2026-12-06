"""Public REST API keys with scopes and usage metering (F148).

A Rental API Key lets another system call ``frappe_rental.api.v1.*`` without a login. The caller sends
``X-Rental-Api-Key: <token>``; the token looks like ``RAK-00001.<secret>`` and is shown once, when the key is
created or rotated. Only a SHA-256 of the secret is stored (the secret is long and random, so a plain hash is
enough). A key runs as the user it was made for, so that user's Frappe permissions still apply on top of the
key's scopes.

Each call is checked in this order: key exists and the secret matches, key is enabled and not expired, the
user is enabled, the scope is granted, the per-minute limit is not used up. Refused calls are counted in
``denied``. Usage is stored per key and day (Rental API Usage) and kept ``KEEP_DAYS`` days.
"""

import hashlib
import hmac
import secrets
import time

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, now_datetime, nowdate

KEY, USAGE = "Rental API Key", "Rental API Usage"
HEADER = "X-Rental-Api-Key"
KEEP_DAYS = 400
ROLES = {"Rental Admin", "System Manager"}

SCOPES = {
	"catalogue:read": "List published items and prices",
	"availability:read": "Search free units for a period",
	"bookings:read": "Read bookings",
	"bookings:write": "Create draft or held bookings",
}


class RateLimited(frappe.ValidationError):
	http_status_code = 429


def check_permission() -> None:
	if not ROLES & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def parse_scopes(value) -> list[str]:
	items = value.replace("\n", ",").split(",") if isinstance(value, str) else (value or [])
	return list(dict.fromkeys(s.strip() for s in items if s and s.strip()))


def _hash(secret: str) -> str:
	return hashlib.sha256(secret.encode()).hexdigest()


def _new_secret(doc) -> str:
	secret = secrets.token_urlsafe(32)
	doc.key_prefix = secret[:4]
	doc.secret_hash = _hash(secret)
	return secret


def token_for(doc, secret: str) -> str:
	return f"{doc.name}.{secret}"


def validate(doc, method=None) -> None:
	"""Rental API Key validate hook."""
	scopes = parse_scopes(doc.scopes)
	bad = [s for s in scopes if s not in SCOPES]
	if not scopes or bad:
		frappe.throw(_("Choose scopes from: {0}").format(", ".join(SCOPES)))
	doc.scopes = ", ".join(scopes)
	if cint(doc.rate_limit) < 1:
		frappe.throw(_("The limit must be at least 1 call per minute"))
	if doc.expires_on and getdate(doc.expires_on) < getdate(nowdate()) and doc.is_new():
		frappe.throw(_("The expiry date is in the past"))


def create(title: str, user: str, scopes, expires_on: str | None = None, rate_limit: int = 60) -> dict:
	"""Make a key. The token is returned here and never again."""
	check_permission()
	doc = frappe.new_doc(KEY)
	doc.update(
		{
			"title": title,
			"user": user,
			"scopes": ", ".join(parse_scopes(scopes)),
			"expires_on": expires_on or None,
			"rate_limit": cint(rate_limit) or 60,
			"enabled": 1,
		}
	)
	secret = _new_secret(doc)
	doc.insert()
	return {"name": doc.name, "token": token_for(doc, secret)}


def rotate(name: str) -> dict:
	"""Replace the secret. The old token stops working at once."""
	check_permission()
	doc = frappe.get_doc(KEY, name)
	secret = _new_secret(doc)
	doc.rotated_on = now_datetime()
	doc.save()
	return {"name": doc.name, "token": token_for(doc, secret)}


def set_enabled(name: str, enabled: bool) -> dict:
	check_permission()
	doc = frappe.get_doc(KEY, name)
	doc.enabled = 1 if enabled else 0
	doc.save()
	return {"name": name, "enabled": doc.enabled}


def _day_row(key: str, day: str) -> str | None:
	return frappe.db.get_value(USAGE, {"api_key": key, "day": day}, "name")


def _count(key: str, field: str) -> None:
	"""Add one to today's counter. Written straight away so a GET (which Frappe would roll back) still counts."""
	day = nowdate()
	row = _day_row(key, day)
	if not row:
		frappe.get_doc({"doctype": USAGE, "api_key": key, "day": day, "calls": 0, "denied": 0}).insert(
			ignore_permissions=True  # system metering row, the caller may have no access to it
		)
		row = _day_row(key, day)
	frappe.db.sql(f"update `tab{USAGE}` set `{field}` = `{field}` + 1 where name = %s", (row,))
	if field == "calls":
		frappe.db.sql(
			f"update `tab{KEY}` set calls_total = calls_total + 1, last_used = %s where name = %s",
			(now_datetime(), key),
		)
	frappe.db.commit()  # metering must survive a failing or read-only request


def _within_limit(name: str, limit: int) -> bool:
	bucket = frappe.cache.make_key(f"rental_api_rl|{name}|{int(time.time() // 60)}")
	used = frappe.cache.incr(bucket)
	if used == 1:
		frappe.cache.expire(bucket, 120)
	return used <= limit


def authenticate(token: str | None, scope: str | None) -> dict:
	"""Check a token for a scope (None: any valid key), meter the call, and return ``{"name", "user"}``. Raises on any refusal."""
	if not token or "." not in token:
		frappe.throw(_("Send your API key in the {0} header").format(HEADER), frappe.AuthenticationError)
	name, _sep, secret = token.partition(".")
	row = frappe.db.get_value(
		KEY,
		name,
		["name", "enabled", "user", "scopes", "expires_on", "rate_limit", "secret_hash"],
		as_dict=True,
	)
	if not row or not hmac.compare_digest(row.secret_hash or "", _hash(secret)):
		frappe.throw(_("Invalid API key"), frappe.AuthenticationError)
	if not row.enabled or (row.expires_on and getdate(row.expires_on) < getdate(nowdate())):
		_count(name, "denied")
		frappe.throw(_("This API key is switched off or has expired"), frappe.AuthenticationError)
	if not frappe.db.get_value("User", row.user, "enabled"):
		_count(name, "denied")
		frappe.throw(_("The user behind this API key is disabled"), frappe.AuthenticationError)
	if scope and scope not in parse_scopes(row.scopes):
		_count(name, "denied")
		frappe.throw(_("This API key does not have the {0} scope").format(scope), frappe.PermissionError)
	if not _within_limit(name, cint(row.rate_limit)):
		_count(name, "denied")
		frappe.throw(_("Too many calls. Try again in a minute."), RateLimited)
	_count(name, "calls")
	return {"name": name, "user": row.user}


def usage(name: str, days: int = 30) -> list[dict]:
	return frappe.get_all(
		USAGE,
		filters={"api_key": name, "day": [">=", add_days(nowdate(), -cint(days))]},
		fields=["day", "calls", "denied"],
		order_by="day desc",
	)


def keys() -> list[dict]:
	check_permission()
	rows = frappe.get_all(
		KEY,
		fields=[
			"name",
			"title",
			"user",
			"scopes",
			"enabled",
			"expires_on",
			"rate_limit",
			"key_prefix",
			"last_used",
			"calls_total",
			"rotated_on",
		],
		order_by="creation desc",
	)
	today = nowdate()
	for r in rows:
		r["calls_today"] = frappe.db.get_value(USAGE, {"api_key": r.name, "day": today}, "calls") or 0
	return rows


def purge_usage() -> int:
	"""Scheduler (daily): drop usage rows older than KEEP_DAYS."""
	old = frappe.get_all(USAGE, filters={"day": ["<", add_days(nowdate(), -KEEP_DAYS)]}, pluck="name")
	for name in old:
		frappe.delete_doc(USAGE, name, ignore_permissions=True, force=True)  # retention job, system user
	return len(old)
