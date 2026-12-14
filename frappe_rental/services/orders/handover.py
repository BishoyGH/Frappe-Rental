"""Handover and return (R050): the moment rent, meters and billing start, and the moment a unit comes back.

A Rental Handover lists the units handed over (or back), a checklist from the Rental Type, photos and the
customer's signature. `complete` does the work, once:

Check-out, per unit: a requested line is given its unit (`lines.assign`), rent starts (`lines.start`, which
makes the order Active), the meter starts and billing runs from its reading, the unit becomes Occupied and is
deployed to the order's Location, and stock leaves its Warehouse for the Rented Out warehouse.
Return: the meter is read and extra use queued, the unit goes home, and a damaged or missing unit becomes an
Issue and moves to Maintenance.

Stock leaves a Warehouse and is supplied to a Location; both are used (see the decisions page).
"""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.core.unit import find_unit
from frappe_rental.services.operations import events
from frappe_rental.services.orders import issues, lines, meters

OUT = "Check-out"
BACK = "Return"


def validate(doc) -> None:
	before = doc.get_doc_before_save()
	if before and before.status == "Done":
		frappe.throw(_("A completed handover cannot be changed"))
	if doc.status == "Done":
		return  # the save at the end of `complete`
	order = frappe.get_doc("Rental Order", doc.rental_order)
	if order.status not in ("Confirmed", "Active"):
		frappe.throw(
			_("Order {0} is {1}; hand over confirmed or active orders only").format(
				order.name, _(order.status)
			)
		)
	if doc.scan_input:
		add_scan(doc, doc.scan_input)
		doc.scan_input = None
	if doc.is_new() and not doc.checks:
		seed_checks(doc, order)
	doc.location = doc.location or order.location
	for line in doc.lines:
		_resolve_line(doc, order, line)
	if not doc.lines:
		frappe.throw(_("Add at least one unit"))


def seed_checks(doc, order) -> None:
	rows = frappe.get_all(
		"Rental Type Checklist Item",
		filters={"parent": order.rental_type, "parenttype": "Rental Type"},
		fields=["check", "applies_to"],
		order_by="idx asc",
	)
	for row in rows:
		if row.applies_to in (None, "", "Both", doc.handover_type):
			doc.append("checks", {"check": row.check})


def add_scan(doc, code: str) -> str:
	unit = find_unit(code.strip())
	if not unit:
		frappe.throw(_("No unit found for {0}").format(code))
	if not any(row.rental_unit == unit for row in doc.lines):
		doc.append("lines", {"rental_unit": unit})
	return unit


def _resolve_line(doc, order, line) -> None:
	"""Match a handover line to the order line it fills."""
	values = frappe.db.get_value("Rental Unit", line.rental_unit, ["rental_item", "status"], as_dict=True)
	if not values:
		frappe.throw(_("Row {0}: unit {1} does not exist").format(line.idx, line.rental_unit))
	line.rental_item = values.rental_item
	line.qty = flt(line.qty) or 1
	taken = {r.row_key for r in doc.lines if r is not line and r.row_key}
	if doc.handover_type == BACK:
		match = [
			row
			for row in order.lines
			if row.rental_unit == line.rental_unit and row.handed_over_on and not row.returned_on
		]
		if not match:
			frappe.throw(_("Row {0}: {1} is not out on this order").format(line.idx, line.rental_unit))
		line.row_key = match[0].row_key
		return
	if line.row_key and line.row_key not in taken and any(r.row_key == line.row_key for r in order.lines):
		return
	candidates = [row for row in order.lines if row.row_key not in taken and not row.handed_over_on]
	exact = [row for row in candidates if row.rental_unit == line.rental_unit]
	open_requests = [
		row
		for row in candidates
		if row.request_status in lines.OPEN and (not row.rental_item or row.rental_item == values.rental_item)
	]
	pick = (exact or open_requests or [None])[0]
	if not pick:
		frappe.throw(
			_("Row {0}: {1} fills no line of order {2}").format(line.idx, line.rental_unit, order.name)
		)
	line.row_key = pick.row_key


def complete(doc) -> None:
	"""Do the handover. Idempotent: a Done handover is left alone."""
	if doc.status == "Done":
		return
	order = frappe.get_doc("Rental Order", doc.rental_order)
	at = doc.handover_on or now_datetime()
	out = doc.handover_type == OUT
	stock_rows = []
	for row in doc.lines:
		if out:
			_check_out(doc, order, row, at)
		else:
			_return(doc, order, row, at)
		stock_rows.append(_stock_row(doc, row, out))
	_move_stock(doc, order, [r for r in stock_rows if r])
	doc.handover_on = at
	doc.status = "Done"
	doc.save()
	events.emit("handover_done" if out else "returned", doc)


def _check_out(doc, order, row, at) -> None:
	line = lines.find(order, row.row_key)
	if line.request_status and not line.rental_unit:
		lines.assign(order, row.row_key, row.rental_unit)
	elif line.rental_unit != row.rental_unit:
		frappe.throw(_("Row {0}: line {1} is booked on unit {2}").format(row.idx, line.idx, line.rental_unit))
	lines.start(order, row.row_key, at)
	rtype = frappe.get_cached_doc("Rental Type", order.rental_type)
	if row.meter_reading or rtype.meter_unit:
		meters.record(row.rental_unit, row.meter_reading, "Check-out", order.name, row.row_key, at, row.photo)
		meters.start_billing(row.rental_unit, row.meter_reading)
	unit = frappe.db.get_value(
		"Rental Unit", row.rental_unit, ["location", "identification_mode", "serial_no"], as_dict=True
	)
	row.from_location = unit.location
	values = {}
	if unit.identification_mode != "Pooled":
		values["status"] = "Occupied"
	if doc.location:
		values["location"] = doc.location
	if values:
		frappe.db.set_value("Rental Unit", row.rental_unit, values)
	if unit.serial_no:
		frappe.db.set_value(
			"Serial No", unit.serial_no, {"rental_order": order.name, "rental_customer": order.customer}
		)


def _return(doc, order, row, at) -> None:
	line = lines.find(order, row.row_key)
	frappe.db.set_value("Rental Order Line", line.name, "returned_on", at, update_modified=False)
	line.returned_on = at
	if row.meter_reading:
		meters.close_period(
			order, row.row_key, row.meter_reading, str(at)[:10], at, source="Return", photo=row.photo
		)
	unit = frappe.db.get_value(
		"Rental Unit", row.rental_unit, ["identification_mode", "serial_no"], as_dict=True
	)
	home = frappe.db.get_value(
		"Rental Handover Line",
		{"rental_unit": row.rental_unit, "from_location": ["is", "set"], "parent": ["in", _outs(order.name)]},
		"from_location",
	)
	values = {}
	if unit.identification_mode != "Pooled":
		values["status"] = "Available" if row.condition == "Good" else "Maintenance"
	if home:
		values["location"] = home
	if values:
		frappe.db.set_value("Rental Unit", row.rental_unit, values)
	if unit.serial_no:
		frappe.db.set_value("Serial No", unit.serial_no, {"rental_order": None, "rental_customer": None})
	if row.condition != "Good":
		issues.report(
			order.name,
			_("{0}: {1} on return").format(row.rental_unit, _(row.condition)),
			unit=row.rental_unit,
			kind="Damage",
			description=row.notes,
			photo=row.photo,
		)


def _outs(order: str) -> list[str]:
	return frappe.get_all(
		"Rental Handover",
		filters={"rental_order": order, "handover_type": OUT, "status": "Done"},
		pluck="name",
	) or [""]


def _stock_row(doc, row, out: bool) -> dict | None:
	unit = frappe.db.get_value(
		"Rental Unit", row.rental_unit, ["warehouse", "serial_no", "rental_item"], as_dict=True
	)
	item_code = frappe.db.get_value("Rental Item", unit.rental_item, "item_code")
	if not item_code or not frappe.db.get_value("Item", item_code, "is_stock_item"):
		return None
	warehouse = doc.warehouse or unit.warehouse
	rented_out = frappe.db.get_single_value("Rental Settings", "rented_out_warehouse")
	if not warehouse or not rented_out or warehouse == rented_out:
		return None
	src, dst = (warehouse, rented_out) if out else (rented_out, warehouse)
	result = {"item_code": item_code, "qty": flt(row.qty) or 1, "s_warehouse": src, "t_warehouse": dst}
	if unit.serial_no:
		result["serial_no"] = unit.serial_no
		result["qty"] = 1
	return result


def _move_stock(doc, order, rows: list[dict]) -> None:
	if rows:
		doc.stock_entry = compat.stock_transfer(order.company, rows)


def form(order, handover_type: str = OUT) -> dict:
	"""Units a handover of this order can cover, with the checks to tick."""
	if handover_type not in (OUT, BACK):
		frappe.throw(_("Choose check-out or return"))
	units = [
		{"rental_unit": r.rental_unit, "rental_item": r.rental_item, "handed_over_on": r.handed_over_on}
		for r in order.lines
		if r.rental_unit and (r.returned_on is None if handover_type == BACK else not r.handed_over_on)
	]
	checks = frappe.get_all(
		"Rental Type Checklist Item",
		filters={"parent": order.rental_type, "parenttype": "Rental Type"},
		fields=["check", "applies_to"],
		order_by="idx asc",
	)
	checks = [c.check for c in checks if c.applies_to in (None, "", "Both", handover_type)]
	return {"order": order.name, "customer": order.customer_name, "units": units, "checks": checks}


def create_and_complete(order_name, handover_type, units, checks, signed_by, signature, notes) -> dict:
	if not units:
		frappe.throw(_("Add at least one unit"))
	doc = frappe.get_doc(
		{
			"doctype": "Rental Handover",
			"rental_order": order_name,
			"handover_type": handover_type,
			"signed_by": signed_by,
			"signature": signature,
			"notes": notes,
			"lines": [
				{
					"rental_unit": u.get("rental_unit"),
					"condition": u.get("condition") or "Good",
					"meter_reading": u.get("meter_reading"),
					"notes": u.get("notes"),
				}
				for u in units
			],
		}
	)
	doc.insert()
	for row in doc.checks:
		if hasattr(row, "done") and row.check in checks:
			row.done = 1
	doc.save()
	doc.complete()
	return {"name": doc.name, "status": doc.status}
