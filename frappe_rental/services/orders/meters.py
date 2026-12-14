"""Meters (R050): ONE counter per machine, read at handover, at a technician visit and at the end of a term.

A Rental Meter belongs to one Rental Unit. Every reading is a Rental Meter Reading with the previous value and
the use since it. The meter remembers up to which reading extra use was already charged (`billed_reading`), so
`close_period` charges only new use, through `usage.charge_overage` (an unapproved Billable Event until a
manager approves it). Readings never go backwards unless the counter was replaced (`is_reset`).
"""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

METER = "Rental Meter"
READING = "Rental Meter Reading"


def ensure_meter(unit: str) -> str:
	"""The unit's meter, created on first use. Idempotent."""
	name = frappe.db.get_value(METER, {"rental_unit": unit})
	if name:
		return name
	label = frappe.db.get_value("Rental Unit", unit, "unit_name") or unit
	rtype = frappe.db.get_value("Rental Unit", unit, "rental_type")
	doc = frappe.get_doc(
		{
			"doctype": METER,
			"rental_unit": unit,
			"meter_label": label,
			"meter_unit": frappe.db.get_value("Rental Type", rtype, "meter_unit") if rtype else None,
		}
	)
	doc.insert()
	return doc.name


def validate_reading(doc) -> None:
	meter = frappe.get_doc(METER, doc.meter)
	if meter.status != "Active":
		frappe.throw(_("Meter {0} is retired").format(meter.name))
	if doc.is_new():
		doc.previous_reading = meter.last_reading
	if flt(doc.reading) < 0:
		frappe.throw(_("A reading cannot be negative"))
	if meter.last_read_on is not None and flt(doc.reading) < flt(meter.last_reading) and not doc.is_reset:
		frappe.throw(
			_("The reading {0} is below the last one ({1}). Tick the box if the counter was replaced").format(
				flt(doc.reading), flt(meter.last_reading)
			)
		)
	doc.read_on = doc.read_on or now_datetime()
	if doc.is_reset or meter.last_read_on is None:
		doc.used = 0 if meter.last_read_on is None else flt(doc.reading)
	else:
		doc.used = flt(flt(doc.reading) - flt(meter.last_reading), 6)


def after_reading(doc) -> None:
	frappe.db.set_value(
		METER, doc.meter, {"last_reading": doc.reading, "last_read_on": doc.read_on}, update_modified=False
	)


def record(
	unit: str,
	reading: float,
	source: str = "Manual",
	order: str | None = None,
	row_key: str | None = None,
	at=None,
	photo: str | None = None,
	reset: bool = False,
	task: str | None = None,
) -> str:
	doc = frappe.get_doc(
		{
			"doctype": READING,
			"meter": ensure_meter(unit),
			"rental_order": order,
			"order_line": row_key,
			"reading": flt(reading),
			"read_on": at or now_datetime(),
			"source": source,
			"is_reset": 1 if reset else 0,
			"photo": photo,
			"task": task,
		}
	)
	doc.insert()
	return doc.name


def start_billing(unit: str, reading: float) -> None:
	"""Check-out: extra use is charged from this reading on."""
	frappe.db.set_value(METER, ensure_meter(unit), "billed_reading", flt(reading), update_modified=False)


def close_period(order, row_key: str, reading: float, period: str, at=None, reset: bool = False, **kw):
	"""Read the machine and queue the extra-use charge for the use since the last charge. Returns the
	Billable Event (None when use stayed inside the included amount). A second call for the same period and
	reading finds the charge it already made."""
	from frappe_rental.services.orders import lines, usage

	line = lines.find(order, row_key)
	if not line.rental_unit:
		frappe.throw(_("Line {0} has no unit, so there is nothing to read").format(line.idx))
	meter = ensure_meter(line.rental_unit)
	before = frappe.db.get_value(METER, meter, ["billed_reading", "last_reading"], as_dict=True)
	source = kw.pop("source", "Period end")
	record(line.rental_unit, reading, source, order=order.name, row_key=row_key, at=at, reset=reset, **kw)
	if reset:
		used = flt(reading) + max(flt(before.last_reading) - flt(before.billed_reading), 0)
	else:
		used = flt(reading) - flt(before.billed_reading)
	frappe.db.set_value(METER, meter, "billed_reading", flt(reading), update_modified=False)
	return usage.charge_overage(order, row_key, max(used, 0), period)
