"""Availability (T13): busy windows per unit and the overlap rules.

Every booking line and Rental Block that holds a unit writes rows to Rental Availability Cache
(busy_from/busy_to include the Rental Type buffers; an empty busy_to is open-ended). Ranges are
half-open, so a booking ending at 10:00 and another starting at 10:00 do not clash.

Exclusive units allow one overlapping row. Pooled units allow overlapping rows as long as the peak
concurrent quantity stays within `quantity_available`. Writers lock the unit row (SELECT ... FOR
UPDATE) before checking, so two parallel requests for the same unit serialise and the second sees
the first one's rows.
"""

import time
from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import flt, get_datetime

from frappe_rental.services.core import search_cache
from frappe_rental.services.operations import lock_monitor

CACHE = "Rental Availability Cache"
FAR_FUTURE = datetime(9999, 12, 31)
UNAVAILABLE_STATUSES = ("Maintenance", "Blocked", "Retired")


class UnavailableError(frappe.ValidationError):
	pass


def validate_range(start, end) -> None:
	if end and get_datetime(end) <= get_datetime(start):
		frappe.throw(_("To must be after From"))


def busy_window(start, end, rental_type: str | None) -> tuple[datetime, datetime | None]:
	before, after = 0, 0
	if rental_type:
		before, after = frappe.db.get_value(
			"Rental Type", rental_type, ["buffer_before", "buffer_after"]
		) or (0, 0)
	start = get_datetime(start) - timedelta(minutes=int(before or 0))
	end = get_datetime(end) + timedelta(minutes=int(after or 0)) if end else None
	return start, end


def overlapping_rows(
	unit: str,
	start: datetime,
	end: datetime | None,
	exclude: tuple[str, str] | list[tuple[str, str]] | None = None,
	locking: bool = False,
) -> list[dict]:
	"""Cache rows for `unit` whose window intersects [start, end).

	`locking` makes it a locking read, which sees rows committed after this transaction's snapshot;
	writers need that, because a plain read under REPEATABLE READ can miss a parallel writer's rows.
	"""
	end_value = end or FAR_FUTURE
	conditions = ["rental_unit = %(unit)s", "busy_from < %(end)s", "(busy_to is null or busy_to > %(start)s)"]
	values = {"unit": unit, "start": start, "end": end_value}
	excludes = [exclude] if exclude and isinstance(exclude[0], str) else list(exclude or [])
	for i, (ex_dt, ex_name) in enumerate(excludes):
		conditions.append(f"not (source_doctype = %(ex_dt{i})s and source_name = %(ex_name{i})s)")
		values.update({f"ex_dt{i}": ex_dt, f"ex_name{i}": ex_name})
	return frappe.db.sql(
		f"select name, busy_from, busy_to, qty, source_doctype, source_name from `tab{CACHE}` where {' and '.join(conditions)}"
		+ (" for update" if locking else ""),
		values,
		as_dict=True,
	)


def peak_load(rows: list[dict], start: datetime, end: datetime | None) -> float:
	"""Highest concurrent qty of `rows` inside [start, end) (sweep line)."""
	end = end or FAR_FUTURE
	events = []
	for row in rows:
		events.append((max(get_datetime(row["busy_from"]), start), 1, flt(row["qty"])))
		events.append(
			(min(get_datetime(row["busy_to"]) if row["busy_to"] else FAR_FUTURE, end), 0, flt(row["qty"]))
		)
	load = peak = 0.0
	for _when, kind, qty in sorted(events):  # ends (0) sort before starts (1) at the same instant
		load += qty if kind else -qty
		peak = max(peak, load)
	return peak


def capacity(unit_doc, overbook: bool = True) -> float:
	"""Quantity a pooled unit accepts: its available quantity plus the type's overbook percentage (F007)."""
	base = flt(unit_doc.quantity_available)
	if not overbook:
		return base
	pct = frappe.db.get_value(
		"Rental Type",
		frappe.db.get_value("Rental Item", unit_doc.rental_item, "rental_type"),
		"overbook_percent",
	)
	return base + flt(base * flt(pct) / 100, 6) if flt(pct) > 0 else base


def is_available(
	unit: str,
	start,
	end,
	qty: float = 1,
	rental_type: str | None = None,
	exclude=None,
	locking: bool = False,
	overbook: bool = True,
) -> bool:
	"""``overbook=False`` ignores the type's overbook percentage (used to find honest alternatives)."""
	unit_doc = frappe.db.get_value(
		"Rental Unit",
		unit,
		["status", "identification_mode", "quantity_available", "rental_item"],
		as_dict=True,
	)
	if not unit_doc or unit_doc.status in UNAVAILABLE_STATUSES:
		return False
	busy_from, busy_to = busy_window(start, end, rental_type)
	rows = overlapping_rows(unit, busy_from, busy_to, exclude, locking)
	if unit_doc.identification_mode == "Pooled":
		return peak_load(rows, busy_from, busy_to) + flt(qty) <= capacity(unit_doc, overbook)
	return not rows and flt(qty) <= 1


def lock_unit(unit: str) -> None:
	started = time.monotonic()
	try:
		frappe.db.sql("select name from `tabRental Unit` where name = %s for update", unit)
	except frappe.QueryDeadlockError:
		lock_monitor.record_conflict(unit, "deadlock")
		raise
	except frappe.QueryTimeoutError:
		lock_monitor.record_conflict(unit, "timeout")
		raise
	lock_monitor.record_wait(unit, (time.monotonic() - started) * 1000)


def free_units(
	rental_item: str,
	start,
	end,
	qty: float = 1,
	rental_type: str | None = None,
	exclude=None,
	overbook: bool = True,
) -> list[str]:
	units = frappe.get_all(
		"Rental Unit",
		filters={"rental_item": rental_item, "is_group": 0, "status": ["not in", UNAVAILABLE_STATUSES]},
		pluck="name",
		order_by="name asc",
	)
	return [u for u in units if is_available(u, start, end, qty, rental_type, exclude, overbook=overbook)]


def reserve_order(doc) -> None:
	"""Write cache rows for every placed line of a Rental Order. Assigns a free unit to lines without one.

	Lines that are still requests (Requested or Sourcing, no unit yet) reserve nothing. An open-ended order
	reserves to no end date. Idempotent: the order's previous rows are replaced. Raises UnavailableError on a clash.
	"""
	source = ("Rental Order", doc.name)
	# Lock before any plain read: MariaDB 11.8 (innodb_snapshot_isolation) rejects a locking read of
	# rows changed after the transaction's snapshot, so the snapshot must start after the lock.
	lines = [line for line in doc.lines if not is_open_request(line)]
	lock_units_for(lines)
	try:
		_reserve_lines(doc, lines, source)
	except frappe.QueryDeadlockError as e:
		raise UnavailableError(_("Units changed while booking; please try again")) from e


def is_open_request(line) -> bool:
	"""A line supplied after signing that has no unit yet (R046)."""
	return line.get("request_status") in ("Requested", "Sourcing") and not line.get("rental_unit")


def lock_units_for(lines) -> None:
	"""Lock the assigned units, or every unit of the item when a line has none, in name order."""
	units = {line.rental_unit for line in lines if line.rental_unit}
	items = [line.rental_item for line in lines if not line.rental_unit and line.rental_item]
	if items:
		units.update(frappe.get_all("Rental Unit", filters={"rental_item": ["in", items]}, pluck="name"))
	for unit in sorted(units):
		lock_unit(unit)


def line_period(doc, line):
	"""The line's own dates, else the order's. The end is None for an open-ended order."""
	return line.get("from_datetime") or doc.start_datetime, line.get("to_datetime") or doc.end_datetime


def _reserve_lines(doc, lines, source) -> None:
	release(*source)  # the order's own earlier rows are gone, so two of its lines cannot share a unit
	for line in lines:
		start, end = line_period(doc, line)
		if not line.rental_unit:
			candidates = free_units(line.rental_item, start, end, line.qty, doc.rental_type)
			if not candidates:
				raise UnavailableError(_("Row {0}: no free unit of {1}").format(line.idx, line.rental_item))
			line.rental_unit = candidates[0]
			if line.name and not doc.is_new():
				line.db_set("rental_unit", line.rental_unit, update_modified=False)
		lock_unit(line.rental_unit)
		if not is_available(line.rental_unit, start, end, line.qty, doc.rental_type, locking=True):
			raise UnavailableError(
				_("Row {0}: unit {1} is not available for that period").format(line.idx, line.rental_unit)
			)
		_insert(line.rental_unit, *busy_window(start, end, doc.rental_type), line.qty, *source, line.name)


def reserve_block(block) -> None:
	release("Rental Block", block.name)
	lock_unit(block.rental_unit)
	_insert(
		block.rental_unit,
		get_datetime(block.from_datetime),
		get_datetime(block.to_datetime) if block.to_datetime else None,
		1e9,
		"Rental Block",
		block.name,
		None,
	)


def release(source_doctype: str, source_name: str) -> int:
	rows = frappe.get_all(
		CACHE, filters={"source_doctype": source_doctype, "source_name": source_name}, pluck="name"
	)
	for name in rows:
		frappe.db.delete(CACHE, {"name": name})
	if rows:
		search_cache.invalidate()
	return len(rows)


def _insert(unit, busy_from, busy_to, qty, source_doctype, source_name, source_row) -> None:
	row = frappe.get_doc(
		{
			"doctype": CACHE,
			"rental_unit": unit,
			"busy_from": busy_from,
			"busy_to": busy_to,
			"qty": qty,
			"source_doctype": source_doctype,
			"source_name": source_name,
			"source_row": source_row,
		}
	)
	row.flags.ignore_links = (
		True  # the source may still be unsaved when it reserves (e.g. a hold during validate)
	)
	row.insert(ignore_permissions=True)  # cache is system-maintained; callers already checked the source doc
	search_cache.invalidate()
