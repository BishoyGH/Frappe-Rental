"""Metered usage (T49): meter readings, allowance and overage billing.

- Readings are Rental Meter Reading rows per booking and unit. Handovers record them from each line's
  `meter_reading` (source Check-out or Return); staff or devices add Interim/API readings.
- Usage per unit = latest reading minus the first one. Readings may not go backwards.
- Allowance and rate: a contract booking uses the contract's `included_allowance` and `overage_rate`
  (CONTRACTS usage terms); otherwise the Rental Type's `included_allowance` (per booking) and
  `overage_rate`. Allowance is per booking.
- F269 to F274: readings link to a Rental Meter on the unit (found automatically). Usage follows each meter's
  readings in time order and survives a rollover (dial back to zero) or a reset. A reading that goes back,
  or jumps more than the meter's limit, is saved as Pending and waits for a manager (`review`); Pending and
  Rejected readings never count. An estimated reading is dropped once a true one follows it (true-up).
  Contract-wide periods, tiers and billing live in `meter_periods`; swap, reset and the review queue here.
- When the last unit comes back, `settle` queues usage above the allowance as one Overage Billable
  Event (once per booking). Cancelling a return removes its readings and a not-yet-invoiced Overage.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime, now_datetime

from frappe_rental.services.billing import billable_events

DOCTYPE = "Rental Meter Reading"


def _link_meter(doc) -> None:
	if doc.meter:
		unit = frappe.db.get_value("Rental Meter", doc.meter, "rental_unit")
		if unit != doc.rental_unit:
			frappe.throw(_("Meter {0} belongs to another unit").format(doc.meter))
		return
	doc.meter = frappe.db.get_value(
		"Rental Meter", {"rental_unit": doc.rental_unit, "status": "Active"}, "name", order_by="creation"
	)


def validate_reading(doc) -> None:
	if flt(doc.reading) < 0:
		frappe.throw(_("A reading cannot be negative"))
	if frappe.db.get_value("Rental Booking", doc.rental_booking, "docstatus") != 1:
		frappe.throw(_("Readings are taken on submitted bookings only"))
	units = {
		r.rental_unit
		for r in frappe.get_all(
			"Rental Booking Line", filters={"parent": doc.rental_booking}, fields=["rental_unit"]
		)
	}
	if doc.rental_unit not in units:
		frappe.throw(_("{0} is not on booking {1}").format(doc.rental_unit, doc.rental_booking))
	_link_meter(doc)
	meter = frappe.db.get_value("Rental Meter", doc.meter, ["meter_unit", "status"], as_dict=True)
	if meter and meter.status != "Active" and doc.is_new():
		frappe.throw(_("Meter {0} is no longer in use").format(doc.meter))
	doc.meter_unit = (meter and meter.meter_unit) or _terms(doc.rental_booking)["meter_unit"]
	if doc.meter:
		if doc.is_new() or doc.has_value_changed("reading"):
			_sanity(doc)
		return
	last = frappe.get_all(
		DOCTYPE,
		filters={
			"rental_booking": doc.rental_booking,
			"rental_unit": doc.rental_unit,
			"name": ["!=", doc.name or ""],
			"read_on": ["<=", doc.read_on],
		},
		fields=["reading"],
		order_by="read_on desc",
		limit=1,
	)
	if last and flt(doc.reading) < flt(last[0].reading):
		frappe.throw(_("The meter cannot go back from {0} to {1}").format(last[0].reading, doc.reading))


def _sanity(doc) -> None:
	"""Meter readings: a rollover is understood, a reset is trusted, anything odd waits for a manager."""
	doc.rolled_over = 0
	doc.review_status = None
	doc.review_reason = None
	if doc.is_reset:
		return
	m = frappe.db.get_value("Rental Meter", doc.meter, ["rollover_limit", "max_jump"], as_dict=True)
	filters = {"meter": doc.meter, "name": ["!=", doc.name or ""], "read_on": ["<=", doc.read_on]}
	if not doc.estimated:
		filters["estimated"] = 0
	rows = [
		r
		for r in frappe.get_all(
			DOCTYPE,
			filters=filters,
			fields=["reading", "review_status"],
			order_by="read_on desc, creation desc",
			limit=5,
		)
		if r.review_status not in ("Pending", "Rejected")
	]
	if not rows:
		return
	prev = flt(rows[0].reading)
	jump = flt(doc.reading) - prev
	limit = flt(m.rollover_limit)
	if jump < 0:
		if limit and prev >= 0.9 * limit and flt(doc.reading) <= limit:
			doc.rolled_over = 1
			jump = limit - prev + flt(doc.reading)
		else:
			doc.review_status = "Pending"
			doc.review_reason = _("Lower than the last reading ({0})").format(prev)
			return
	if flt(m.max_jump) and jump > flt(m.max_jump):
		doc.review_status = "Pending"
		doc.review_reason = _("Jumped {0}, more than the {1} allowed").format(flt(jump, 3), flt(m.max_jump))


def record(
	booking: str,
	unit: str,
	reading,
	source: str = "API",
	read_on=None,
	handover=None,
	meter=None,
	estimated=0,
	is_reset=0,
	timesheet=None,
	visit=None,
	ignore_permissions=False,
) -> str:
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_booking": booking,
			"rental_unit": unit,
			"reading": flt(reading),
			"read_on": read_on or now_datetime(),
			"source": source,
			"rental_handover": handover,
			"meter": meter,
			"estimated": cint(estimated),
			"is_reset": cint(is_reset),
			"rental_timesheet": timesheet,
			"source_visit": visit,
		}
	)
	doc.flags.ignore_permissions = (
		bool(handover) or ignore_permissions
	)  # handover submit was permission-checked
	doc.insert()
	return doc.name


def record_for_customer(
	booking: str, unit: str, reading, meter: str, photo_name: str | None = None, photo_data: str | None = None
) -> str:
	"""A customer's own reading from the portal. The caller has checked the contract belongs to them.

	F332: an optional photo of the meter (JPG or PNG data URL) is kept as a private file on the reading."""
	if photo_data and not str(photo_data).startswith(("data:image/jpeg", "data:image/png")):
		frappe.throw(_("Send the photo as a JPG or PNG picture"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_booking": booking,
			"rental_unit": unit,
			"reading": flt(reading),
			"read_on": now_datetime(),
			"source": "Interim",
			"meter": meter,
		}
	)
	doc.flags.ignore_permissions = True  # a portal customer has no desk rights; ownership checked by the API
	doc.insert()
	if photo_data:
		from frappe_rental.services.setup import attachments

		file = attachments.add(doc, photo_name or "meter", photo_data)
		doc.db_set("photo", file["file_url"], update_modified=False)
	return doc.name


def _terms(booking: str) -> dict:
	b = frappe.db.get_value("Rental Booking", booking, ["rental_type", "rental_contract"], as_dict=True)
	rtype = (
		frappe.db.get_value(
			"Rental Type", b.rental_type, ["meter_unit", "included_allowance", "overage_rate"], as_dict=True
		)
		or frappe._dict()
	)
	out = {
		"meter_unit": rtype.meter_unit,
		"allowance": flt(rtype.included_allowance),
		"rate": flt(rtype.overage_rate),
	}
	if b.rental_contract:
		c = frappe.db.get_value(
			"Rental Contract",
			b.rental_contract,
			["included_allowance", "allowance_unit", "overage_rate"],
			as_dict=True,
		)
		if c and (flt(c.included_allowance) or flt(c.overage_rate)):
			out = {
				"meter_unit": c.allowance_unit or out["meter_unit"],
				"allowance": flt(c.included_allowance),
				"rate": flt(c.overage_rate),
			}
	return out


def counted(rows: list) -> list:
	"""Readings that count: not waiting for review, not rejected, and no estimate that a true reading follows."""
	ok = [r for r in rows if r.get("review_status") not in ("Pending", "Rejected")]
	out = []
	for i, r in enumerate(ok):
		if r.get("estimated") and any(
			not o.get("estimated") and _same_meter(o, r) and o["read_on"] >= r["read_on"] for o in ok[i + 1 :]
		):
			continue
		out.append(r)
	return out


def _same_meter(a, b) -> bool:
	return (a.get("meter") or a["rental_unit"]) == (b.get("meter") or b["rental_unit"])


def series(rows: list, limits: dict | None = None) -> dict:
	"""{meter or unit: [(read_on, cumulative use, reading)]}. Rows are in time order; a rollover adds the
	distance round the dial, a reset adds nothing."""
	limits = limits or {}
	out: dict = {}
	for r in counted(rows):
		key = r.get("meter") or r["rental_unit"]
		pts = out.setdefault(key, [])
		reading = flt(r["reading"])
		if not pts:
			pts.append((r["read_on"], 0.0, reading, r["rental_unit"]))
			continue
		prev = pts[-1]
		if r.get("is_reset"):
			step = 0.0
		elif reading >= prev[2]:
			step = reading - prev[2]
		else:
			limit = flt(limits.get(key))
			step = (limit - prev[2]) + reading if limit and reading <= limit else 0.0
		pts.append((r["read_on"], prev[1] + step, reading, r["rental_unit"]))
	return out


def _fields() -> list[str]:
	return ["rental_unit", "reading", "read_on", "meter", "estimated", "is_reset", "review_status"]


def limits_for(rows: list) -> dict:
	meters = {r["meter"] for r in rows if r.get("meter")}
	return {
		m.name: m.rollover_limit
		for m in frappe.get_all(
			"Rental Meter", filters={"name": ["in", list(meters)]}, fields=["name", "rollover_limit"]
		)
		if meters
	}


def window_use(pts: list, start=None, end=None) -> tuple[float, float, float]:
	"""(used, first reading, last reading) of one series between two datetimes (None: unbounded)."""
	start = get_datetime(start) if start else None
	end = get_datetime(end) if end else None
	inside = [p for p in pts if not end or get_datetime(p[0]) <= end]
	if not inside:
		return 0.0, 0.0, 0.0
	before = [p for p in inside if start and get_datetime(p[0]) <= start]
	base = before[-1] if before else inside[0]
	last = inside[-1]
	return flt(last[1] - base[1], 3), flt(base[2], 3), flt(last[2], 3)


def usage(booking: str) -> dict:
	"""{unit: used} and the total, from the readings of this booking."""
	rows = frappe.get_all(
		DOCTYPE, filters={"rental_booking": booking}, fields=_fields(), order_by="read_on asc, creation asc"
	)
	per_unit: dict = {}
	for pts in series(rows, limits_for(rows)).values():
		unit = pts[0][3]
		per_unit[unit] = flt(per_unit.get(unit, 0) + window_use(pts)[0], 3)
	return {"units": per_unit, "total": flt(sum(per_unit.values()), 3)}


def summary(booking: str) -> dict:
	terms = _terms(booking)
	used = usage(booking)
	over = max(0.0, used["total"] - terms["allowance"])
	return {**terms, **used, "overage": flt(over, 3), "amount": flt(over * terms["rate"], 2)}


def settle(booking: str) -> str | None:
	"""Queue the overage as one Billable Event; safe to run twice. A contract that counts the allowance over a
	period (F270) bills it from `meter_periods` instead."""
	contract = frappe.db.get_value("Rental Booking", booking, "rental_contract")
	if (
		contract
		and (frappe.db.get_value("Rental Contract", contract, "allowance_period") or "Per booking")
		!= "Per booking"
	):
		return None
	s = summary(booking)
	if s["amount"] <= 0:
		return None
	doc = frappe.get_doc("Rental Booking", booking)
	return billable_events.add(
		booking,
		"Overage",
		s["amount"],
		description=_("{0} {1} above the {2} included").format(
			s["overage"], s["meter_unit"] or "", s["allowance"]
		),
		source=doc,
	)


def from_handover(doc) -> None:
	"""Handover submit: record line readings; settle once everything is back."""
	source = "Check-out" if doc.handover_type == "Check-out" else "Return"
	for line in doc.lines:
		if line.rental_unit and flt(line.meter_reading):
			record(doc.rental_booking, line.rental_unit, line.meter_reading, source, doc.posted_on, doc.name)
	if (
		source == "Return"
		and frappe.db.get_value("Rental Booking", doc.rental_booking, "status") == "Returned"
	):
		settle(doc.rental_booking)


def on_handover_cancel(doc) -> None:
	for name in frappe.get_all(DOCTYPE, filters={"rental_handover": doc.name}, pluck="name"):
		frappe.delete_doc(DOCTYPE, name, ignore_permissions=True)  # part of the permitted cancel
	if doc.handover_type == "Return":
		for name in frappe.get_all(
			"Rental Billable Event",
			filters={"rental_booking": doc.rental_booking, "event_type": "Overage", "status": "Pending"},
			pluck="name",
		):
			# system clean-up of this booking's own pending overage rows when its meter reading is corrected
			frappe.delete_doc("Rental Billable Event", name, ignore_permissions=True)


# ---- Meters: swap, reset, estimate, review (F269, F273, F272) ----


def _need(meter: str) -> frappe._dict:
	m = frappe.db.get_value(
		"Rental Meter",
		meter,
		["name", "rental_unit", "status", "meter_unit", "kind", "meter_label", "rollover_limit", "max_jump"],
		as_dict=True,
	)
	if not m:
		frappe.throw(_("Meter not found"), frappe.DoesNotExistError)
	return m


def last_reading(meter: str) -> dict | None:
	rows = frappe.get_all(
		DOCTYPE,
		filters={"meter": meter},
		fields=["name", "reading", "read_on", "estimated", "review_status", "rental_booking"],
		order_by="read_on desc, creation desc",
		limit=10,
	)
	rows = [r for r in rows if r.review_status not in ("Pending", "Rejected")]
	return rows[0] if rows else None


def create_meter(
	unit, kind="Hours", meter_unit=None, start_value=0, rollover_limit=0, max_jump=0, label=None
) -> str:
	doc = frappe.get_doc(
		{
			"doctype": "Rental Meter",
			"rental_unit": unit,
			"kind": kind,
			"meter_unit": meter_unit,
			"start_value": flt(start_value),
			"rollover_limit": flt(rollover_limit),
			"max_jump": flt(max_jump),
			"meter_label": label or _("Meter of {0}").format(unit),
		}
	)
	doc.insert()
	return doc.name


def swap(meter: str, new_start_value=0, final_reading=None, booking=None, label=None) -> str:
	"""Replace a worn or broken meter. The old one keeps its history and is marked Replaced; the unit's use
	continues on the new one. Pass the old meter's last reading (with a booking) to close it off."""
	m = _need(meter)
	if m.status != "Active":
		frappe.throw(_("Meter {0} is already replaced or retired").format(meter))
	if final_reading not in (None, "") and booking:
		record(booking, m.rental_unit, final_reading, "Interim", meter=meter)
	frappe.db.set_value("Rental Meter", meter, "status", "Replaced")
	new = create_meter(
		m.rental_unit,
		m.kind,
		m.meter_unit,
		new_start_value,
		m.rollover_limit,
		m.max_jump,
		label or m.meter_label,
	)
	frappe.db.set_value("Rental Meter", meter, "replaced_by", new)
	return new


def reset(meter: str, booking: str, final_reading, new_value=0, read_on=None) -> dict:
	"""Set a meter back (for example to zero) without losing history: the last reading is kept and the new
	starting point adds no use."""
	m = _need(meter)
	if m.status != "Active":
		frappe.throw(_("Meter {0} is no longer in use").format(meter))
	if final_reading in (None, ""):
		frappe.throw(_("Enter the last reading before the reset"))
	a = record(booking, m.rental_unit, final_reading, "Interim", read_on, meter=meter)
	b = record(booking, m.rental_unit, new_value, "Interim", read_on, meter=meter, is_reset=1)
	return {"last": a, "restart": b}


def estimate(meter: str, booking: str, on=None) -> str:
	"""An estimated reading from the average daily use so far; a true reading later replaces it."""
	_need(meter)
	rows = frappe.get_all(
		DOCTYPE,
		filters={"meter": meter},
		fields=_fields() + ["name"],
		order_by="read_on asc, creation asc",
	)
	pts = [p for pts in series(rows, limits_for(rows)).values() for p in pts]
	if len(pts) < 2:
		frappe.throw(_("Two readings are needed to estimate"))
	days = max((get_datetime(pts[-1][0]) - get_datetime(pts[0][0])).total_seconds() / 86400, 1)
	per_day = (pts[-1][1] - pts[0][1]) / days
	on = get_datetime(on or now_datetime())
	more = max((on - get_datetime(pts[-1][0])).total_seconds() / 86400, 0)
	unit = frappe.db.get_value("Rental Meter", meter, "rental_unit")
	return record(booking, unit, flt(pts[-1][2] + per_day * more, 3), "Interim", on, meter=meter, estimated=1)


def review_queue() -> list[dict]:
	return frappe.get_all(
		DOCTYPE,
		filters={"review_status": "Pending"},
		fields=[
			"name",
			"rental_booking",
			"rental_unit",
			"meter",
			"reading",
			"meter_unit",
			"read_on",
			"review_reason",
			"photo",
		],
		order_by="read_on desc",
		limit=200,
	)


def review(reading: str, approve: bool) -> str:
	"""A manager accepts or rejects a flagged reading."""
	from frappe_rental.services.contracts import approvals

	if not approvals.is_approver():
		frappe.throw(_("Only a manager can decide on a flagged reading"), frappe.PermissionError)
	if frappe.db.get_value(DOCTYPE, reading, "review_status") != "Pending":
		frappe.throw(_("This reading is not waiting for review"))
	status = "Approved" if approve else "Rejected"
	frappe.db.set_value(DOCTYPE, reading, "review_status", status)
	return status


def usage_rows(contract=None, unit=None, from_date=None, to_date=None) -> list[dict]:
	"""One row per meter (or per unit without a meter): readings at the start and end of the window, and use."""
	filters: dict = {}
	if unit:
		filters["rental_unit"] = unit
	if contract:
		filters["rental_booking"] = [
			"in",
			frappe.get_all(
				"Rental Booking", filters={"rental_contract": contract, "docstatus": 1}, pluck="name"
			)
			or [""],
		]
	rows = frappe.get_all(DOCTYPE, filters=filters, fields=_fields(), order_by="read_on asc, creation asc")
	meters = {
		m.name: m
		for m in frappe.get_all(
			"Rental Meter", fields=["name", "meter_label", "kind", "meter_unit", "status", "rental_unit"]
		)
	}
	start = f"{from_date} 00:00:00" if from_date else None
	end = f"{to_date} 23:59:59" if to_date else None
	out = []
	for key, pts in series(rows, limits_for(rows)).items():
		used, first, last = window_use(pts, start, end)
		m = meters.get(key)
		out.append(
			{
				"meter": m.name if m else None,
				"label": (m.meter_label if m else None) or key,
				"unit": pts[0][3],
				"kind": m.kind if m else None,
				"meter_unit": m.meter_unit if m else None,
				"status": m.status if m else None,
				"from_reading": first,
				"to_reading": last,
				"used": used,
			}
		)
	return sorted(out, key=lambda r: -r["used"])
