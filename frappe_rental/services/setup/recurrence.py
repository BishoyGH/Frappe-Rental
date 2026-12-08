"""Recurring bookings (F001): a weekly or monthly repeat creates a series of draft bookings.

Every occurrence keeps the first booking's duration and lines. Occurrences whose units are not free are
skipped and listed in a conflict report, so one busy week never blocks the rest of the series. Drafts do not
reserve units; hold or confirm each booking as usual. The series is idempotent by ``series_id``: a client
retry with the same id returns the bookings that already exist instead of creating copies.
"""

import frappe
from dateutil.relativedelta import relativedelta
from frappe import _
from frappe.utils import cint, get_datetime

from frappe_rental.services.core import availability

FREQUENCIES = ("Weekly", "Monthly")
MAX_OCCURRENCES = 52


def occurrences(start, end, frequency: str, count: int, interval: int = 1) -> list[tuple]:
	"""``count`` windows of the same length as ``start`` to ``end``, the first being the original."""
	if frequency not in FREQUENCIES:
		frappe.throw(_("Repeat must be Weekly or Monthly"))
	count, interval = cint(count), max(1, cint(interval))
	if not 2 <= count <= MAX_OCCURRENCES:
		frappe.throw(_("A series needs between 2 and {0} bookings").format(MAX_OCCURRENCES))
	start, end = get_datetime(start), get_datetime(end)
	availability.validate_range(start, end)
	length = end - start
	out = []
	for n in range(count):
		step = n * interval
		first = start + (relativedelta(weeks=step) if frequency == "Weekly" else relativedelta(months=step))
		out.append((first, first + length))
	return out


def _lines_free(data: dict, start, end) -> str | None:
	"""None when every line can be served in the window, else why not."""
	for ln in data.get("lines") or []:
		qty = ln.get("qty") or 1
		if ln.get("rental_unit"):
			ok = availability.is_available(ln["rental_unit"], start, end, qty, data.get("rental_type"))
		else:
			ok = bool(availability.free_units(ln["rental_item"], start, end, qty, data.get("rental_type")))
		if not ok:
			return _("{0} is not available").format(ln.get("rental_unit") or ln["rental_item"])
	return None


def create_series(
	data: dict, frequency: str, count: int, interval: int = 1, series_id: str | None = None
) -> dict:
	"""Create draft bookings for each free occurrence. Returns ``{series_id, created, conflicts}``."""
	if not data.get("lines"):
		frappe.throw(_("Add at least one item"))
	series_id = series_id or frappe.generate_hash(length=10)
	existing = frappe.get_all(
		"Rental Booking", filters={"series_id": series_id}, pluck="name", order_by="from_datetime"
	)
	if existing:
		return {"series_id": series_id, "created": existing, "conflicts": []}
	created, conflicts = [], []
	for start, end in occurrences(data["from_datetime"], data["to_datetime"], frequency, count, interval):
		reason = _lines_free(data, start, end)
		if reason:
			conflicts.append({"from_datetime": start, "to_datetime": end, "reason": reason})
			continue
		doc = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				**{
					k: data.get(k)
					for k in ("customer", "rental_type", "location", "coupon_code", "source")
					if data.get(k)
				},
				"from_datetime": start,
				"to_datetime": end,
				"series_id": series_id,
				"lines": [
					{k: ln.get(k) for k in ("rental_item", "rental_unit", "qty", "group_label") if ln.get(k)}
					for ln in data["lines"]
				],
			}
		)
		doc.insert()
		created.append(doc.name)
	return {"series_id": series_id, "created": created, "conflicts": conflicts}
