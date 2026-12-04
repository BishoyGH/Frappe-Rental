"""Lock monitoring for availability contention (F188).

`availability.lock_unit` times its `SELECT ... FOR UPDATE`. A wait of `SLOW_MS` or more, a deadlock or a lock
timeout is counted per day (and per unit) in the cache, so staff can see which units are contended.
Counting is best effort: a cache failure never affects a booking, and a rare lost update under heavy
contention is acceptable for a monitoring figure. Counters expire after `KEEP_DAYS`.
"""

import json

import frappe
from frappe.utils import add_days, nowdate

SLOW_MS = 50
KEEP_DAYS = 14
TOP_UNITS = 10


def _key(day: str) -> str:
	return frappe.cache.make_key(f"rental_lock_stats|{day}")


def _read(day: str) -> dict:
	"""Raw Redis read (get_value keeps a per-request copy that differs between Frappe majors)."""
	raw = frappe.cache.get(_key(day))
	try:
		data = json.loads(raw) if raw else {}
	except ValueError:
		return {}
	return data if isinstance(data, dict) else {}


def _bump(unit: str | None, field: str, ms: float = 0.0) -> None:
	try:
		day = nowdate()
		data = _read(day)
		data[field] = data.get(field, 0) + 1
		data["max_ms"] = max(data.get("max_ms", 0), round(ms, 1))
		data["total_ms"] = round(data.get("total_ms", 0) + ms, 1)
		if unit:
			units = data.setdefault("units", {})
			units[unit] = units.get(unit, 0) + 1
		frappe.cache.setex(_key(day), KEEP_DAYS * 86400, json.dumps(data))
	except Exception:
		frappe.log_error(title="Rental lock monitor", message=frappe.get_traceback())


def record_wait(unit: str, ms: float) -> None:
	if ms >= SLOW_MS:
		_bump(unit, "waits", ms)


def record_conflict(unit: str | None, kind: str) -> None:
	"""kind: deadlock or timeout."""
	_bump(unit, kind + "s")


def report(days: int = 7) -> dict:
	rows = []
	totals = {"waits": 0, "deadlocks": 0, "timeouts": 0, "max_ms": 0}
	units: dict[str, int] = {}
	for back in range(days):
		day = add_days(nowdate(), -back)
		data = _read(day)
		rows.append(
			{
				"date": day,
				"waits": data.get("waits", 0),
				"deadlocks": data.get("deadlocks", 0),
				"timeouts": data.get("timeouts", 0),
				"max_ms": data.get("max_ms", 0),
			}
		)
		for k in ("waits", "deadlocks", "timeouts"):
			totals[k] += data.get(k, 0)
		totals["max_ms"] = max(totals["max_ms"], data.get("max_ms", 0))
		for unit, n in (data.get("units") or {}).items():
			units[unit] = units.get(unit, 0) + n
	top = sorted(units.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_UNITS]
	return {
		"days": rows,
		"totals": totals,
		"top_units": [{"unit": u, "count": n} for u, n in top],
		"slow_ms": SLOW_MS,
	}
