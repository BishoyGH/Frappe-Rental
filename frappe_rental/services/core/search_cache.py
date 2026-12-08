"""Redis cache for the availability search hot path (F181).

``search.search`` spends its time finding which units are free for a period. That answer only changes when a
busy row (Rental Availability Cache) or a unit, item or type changes, so it is kept in Redis under a key made
of the question and a *generation* number. Every write to those tables bumps the generation (at once, and again
after commit so a reader that started between the two cannot keep a stale answer); old keys are simply never
read again and expire after ``TTL`` seconds. Prices are not cached: they depend on rate cards, seasons and
rules that change independently, and they are computed live for the (short) list of free units.

A Redis failure is never fatal: the search runs uncached.
"""

import hashlib
import json

import frappe

TTL = 120
_GEN = "rental_avail_gen"
_PREFIX = "rental_avail_search"


def _gen_key() -> str:
	return frappe.cache.make_key(_GEN)


def generation() -> int:
	try:
		return int(frappe.cache.get(_gen_key()) or 0)
	except Exception:
		return 0


def bump(doc=None, method=None) -> None:
	"""Invalidate every cached answer. Also usable as a doc event handler."""
	try:
		frappe.cache.incr(_gen_key())
	except Exception:
		frappe.log_error(title="Rental search cache bump", message=frappe.get_traceback())


def invalidate(doc=None, method=None) -> None:
	"""Bump now and once more when the surrounding transaction commits."""
	bump()
	try:
		frappe.db.after_commit.add(bump)
	except Exception:
		pass


def _key(parts: dict) -> str:
	digest = hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()
	return frappe.cache.make_key(f"{_PREFIX}|{generation()}|{digest}")


def get(parts: dict):
	try:
		raw = frappe.cache.get(_key(parts))
		return json.loads(raw) if raw else None
	except Exception:
		return None


def put(parts: dict, value) -> None:
	try:
		frappe.cache.setex(_key(parts), TTL, json.dumps(value, default=str))
	except Exception:
		frappe.log_error(title="Rental search cache put", message=frappe.get_traceback())
