"""Lines supplied after signing (R046).

A customer can sign for "two colour copiers from 1 March" before the machines are chosen. Such a line is a
request: it names a kind, a model or a role, a quantity, a price and a planned start, and moves

  Requested -> Sourcing -> Assigned

The actual Serial No or guard (a Rental Unit) is picked at handover. Rent, meters and billing start at
handover, not at signing (`schedule.line_start`). Cancelling a request before it is assigned is free.
"""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from frappe_rental.services.operations import events
from frappe_rental.services.orders import order as order_service

OPEN = ("Requested", "Sourcing")


def find(order, row_key: str):
	for line in order.lines:
		if line.row_key == row_key:
			return line
	frappe.throw(_("Line {0} is not on order {1}").format(row_key, order.name))


def _editable(order) -> None:
	if order.status in ("Completed", "Cancelled"):
		frappe.throw(_("A {0} order cannot take new lines").format(_(order.status)))


def add_request(
	order,
	kind: str | None = None,
	model: str | None = None,
	qty: float = 1,
	rate: float | None = None,
	start=None,
	rental_item: str | None = None,
) -> str:
	"""Add a request line to a saved order and return its row key."""
	_editable(order)
	if not (kind or model or rental_item):
		frappe.throw(_("Say what is asked for: a kind, a model or an item"))
	order.append(
		"lines",
		{
			"rental_item": rental_item,
			"kind": kind,
			"model": model,
			"qty": qty,
			"rate": flt(rate),
			"price_agreed": 1 if flt(rate) else 0,
			"from_datetime": start,
			"request_status": "Requested",
		},
	)
	order.save()
	return order.lines[-1].row_key


def set_sourcing(order, row_key: str) -> None:
	line = find(order, row_key)
	if line.request_status != "Requested":
		frappe.throw(_("Only a requested line can move to Sourcing"))
	line.request_status = "Sourcing"
	order.save()


def assign(order, row_key: str, unit: str) -> None:
	"""Pick the actual unit for a request. The unit is reserved for the line's period."""
	_editable(order)
	line = find(order, row_key)
	if not line.request_status:
		frappe.throw(_("Line {0} is not a request").format(row_key))
	values = frappe.db.get_value("Rental Unit", unit, ["rental_item", "rental_type", "status"], as_dict=True)
	if not values:
		frappe.throw(_("Unit {0} does not exist").format(unit))
	if line.rental_item and values.rental_item != line.rental_item:
		frappe.throw(_("Unit {0} is not a {1}").format(unit, line.rental_item))
	line.rental_item = line.rental_item or values.rental_item
	line.rental_unit = unit
	line.request_status = "Assigned"
	order.save()
	events.emit("request_assigned", order, key=row_key)


def start(order, row_key: str, at=None) -> None:
	"""Handover: rent, meters and billing of the line start now (or at `at`). The order becomes Active."""
	_editable(order)
	line = find(order, row_key)
	if not line.rental_unit:
		frappe.throw(_("Assign a unit to line {0} before handing it over").format(line.idx))
	if order.status not in ("Confirmed", "Active"):
		frappe.throw(_("Confirm the order before handing anything over"))
	line.handed_over_on = at or now_datetime()
	if order.status == "Confirmed":
		order_service.set_status(order, "Active")
	order.save()


def cancel_request(order, row_key: str) -> None:
	"""Drop a request that was never assigned. Free: nothing was supplied, so nothing is charged."""
	_editable(order)
	line = find(order, row_key)
	if line.request_status not in OPEN or line.rental_unit:
		frappe.throw(_("Only a request that is not yet assigned can be cancelled for free"))
	order.remove(line)
	for i, row in enumerate(order.lines, 1):
		row.idx = i
	if not order.lines:
		frappe.throw(_("Cancel the whole order instead of its last line"))
	order.save()


def unfilled(order_name: str | None = None) -> list[dict]:
	"""Requests still waiting for a unit, oldest planned start first (the Today board and Inbox list these)."""
	filters = {"request_status": ["in", list(OPEN)], "parenttype": "Rental Order"}
	if order_name:
		filters["parent"] = order_name
	rows = frappe.get_all(
		"Rental Order Line",
		filters=filters,
		fields=["parent", "row_key", "kind", "model", "qty", "request_status", "from_datetime"],
		order_by="from_datetime asc",
	)
	live = set(
		frappe.get_all("Rental Order", filters={"status": ["in", ["Confirmed", "Active"]]}, pluck="name")
	)
	return [r for r in rows if r.parent in live]
