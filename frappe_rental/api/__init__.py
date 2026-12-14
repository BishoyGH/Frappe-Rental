"""Whitelisted methods of the staff app (R6). Each one checks permission, validates input and calls a service."""

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime, now_datetime

from frappe_rental.services.contracts import approvals
from frappe_rental.services.core import search as unit_search
from frappe_rental.services.operations import reports
from frappe_rental.services.orders import handover as handover_service
from frappe_rental.services.orders import lines

LIVE = ("Hold", "Confirmed", "Active")
ORDER_ACTIONS = {"hold", "confirm", "sign", "complete", "cancel"}
REPORTS = (
	"Rental Availability",
	"Rental Occupancy",
	"Rental Revenue",
	"Rental Overdue Returns",
	"Rental Unit History",
	"Rental Asset ROI",
)


def _read(doctype: str) -> None:
	frappe.has_permission(doctype, "read", throw=True)


CANCELLED_BY = ("customer", "provider")


def _by(by: str) -> str:
	if by not in CANCELLED_BY:
		frappe.throw(_("Unknown action"))
	return by


def _order(name: str, ptype: str = "write"):
	if not name or not frappe.db.exists("Rental Order", name):
		frappe.throw(_("Order {0} was not found").format(name), frappe.DoesNotExistError)
	doc = frappe.get_doc("Rental Order", name)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def today(location: str | None = None) -> dict:
	_read("Rental Order")
	return reports.today_board(now_datetime(), location=location or None)


@frappe.whitelist()
def calendar(start: str, end: str, rental_type: str | None = None, location: str | None = None) -> list[dict]:
	"""Live orders overlapping the window, one entry per order."""
	_read("Rental Order")
	start, end = get_datetime(start), get_datetime(end)
	filters = {"status": ["in", LIVE], "start_datetime": ["<", end]}
	if rental_type:
		filters["rental_type"] = rental_type
	if location:
		filters["location"] = location
	rows = frappe.get_list(
		"Rental Order",
		filters=filters,
		or_filters=[["end_datetime", ">", start], ["open_ended", "=", 1]],
		fields=[
			"name",
			"customer_name",
			"rental_type",
			"location",
			"status",
			"start_datetime",
			"end_datetime",
		],
		order_by="start_datetime asc",
		limit=500,
	)
	return rows


@frappe.whitelist()
def free_days(year: int, month: int, rental_unit: str | None = None, rental_item: str | None = None) -> dict:
	_read("Rental Unit")
	return unit_search.calendar(cint(year), cint(month), rental_unit or None, rental_item or None)


@frappe.whitelist()
def availability(
	start: str,
	end: str,
	rental_type: str | None = None,
	rental_item: str | None = None,
	qty: float = 1,
	location: str | None = None,
) -> list[dict]:
	_read("Rental Unit")
	return unit_search.search(
		start,
		end,
		rental_type=rental_type or None,
		rental_item=rental_item or None,
		qty=flt(qty) or 1,
		location=location or None,
		limit=100,
	)


@frappe.whitelist()
def booking_options() -> dict:
	"""What step 1 of the booking flow offers: rental types and their items."""
	_read("Rental Type")
	types = frappe.get_list("Rental Type", fields=["name"], order_by="name asc", limit=200)
	items = frappe.get_list(
		"Rental Item", fields=["name", "item_name", "rental_type"], order_by="item_name asc", limit=500
	)
	return {"types": [t.name for t in types], "items": items}


@frappe.whitelist()
def book(
	customer: str,
	rental_type: str,
	start: str,
	end: str,
	rental_item: str | None = None,
	rental_unit: str | None = None,
	qty: float = 1,
	mode: str = "draft",
) -> dict:
	"""Step 3 of the booking flow: create the Rental Order; mode is draft, hold or confirm."""
	frappe.has_permission("Rental Order", "create", throw=True)
	if mode not in ("draft", "hold", "confirm"):
		frappe.throw(_("Choose draft, hold or confirm"))
	if not (customer and rental_type and (rental_item or rental_unit)):
		frappe.throw(_("Choose a customer, a type and what is rented"))
	line = {"rental_item": rental_item, "qty": flt(qty) or 1}
	if rental_unit:
		line["rental_unit"] = rental_unit
		line["rental_item"] = rental_item or frappe.db.get_value("Rental Unit", rental_unit, "rental_item")
	doc = frappe.get_doc(
		{
			"doctype": "Rental Order",
			"customer": customer,
			"rental_type": rental_type,
			"start_datetime": get_datetime(start),
			"end_datetime": get_datetime(end),
			"lines": [line],
		}
	)
	doc.insert()
	if mode == "hold":
		doc.hold()
	elif mode == "confirm":
		doc.hold() if frappe.get_cached_doc("Rental Type", rental_type).requires_hold else None
		doc.confirm()
	doc.reload()
	return {"name": doc.name, "status": doc.status, "grand_total": doc.grand_total}


@frappe.whitelist()
def orders(status: str | None = None, q: str | None = None, limit: int = 100) -> list[dict]:
	_read("Rental Order")
	filters = {}
	if status:
		filters["status"] = status
	or_filters = None
	if q:
		like = f"%{q.strip()}%"
		or_filters = [["name", "like", like], ["customer_name", "like", like]]
	return frappe.get_list(
		"Rental Order",
		filters=filters,
		or_filters=or_filters,
		fields=[
			"name",
			"customer",
			"customer_name",
			"rental_type",
			"status",
			"start_datetime",
			"end_datetime",
			"grand_total",
			"invoiced_amount",
			"paid_amount",
		],
		order_by="modified desc",
		limit=min(cint(limit) or 100, 500),
	)


@frappe.whitelist()
def order(name: str) -> dict:
	doc = _order(name, "read")
	data = doc.as_dict()
	data["requires_contract"] = (
		frappe.get_cached_value("Rental Type", doc.rental_type, "requires_contract") or 0
	)
	data["lines"] = [
		{
			k: row.get(k)
			for k in (
				"row_key",
				"rental_item",
				"rental_unit",
				"kind",
				"model",
				"qty",
				"request_status",
				"from_datetime",
				"to_datetime",
				"amount",
				"returned_on",
			)
		}
		for row in doc.lines
	]
	data["schedule"] = [row.as_dict() for row in doc.schedule]
	data["handovers"] = frappe.get_list(
		"Rental Handover",
		filters={"rental_order": name},
		fields=["name", "handover_type", "status", "handover_on"],
		order_by="creation desc",
	)
	return data


@frappe.whitelist()
def order_action(name: str, action: str, signed_by: str | None = None, by: str = "customer"):
	if action not in ORDER_ACTIONS:
		frappe.throw(_("Unknown action"))
	doc = _order(name)
	if action == "sign":
		doc.sign(signed_by)
	elif action == "cancel":
		return doc.cancel_order(_by(by))
	else:
		getattr(doc, action)()
	return {"name": name, "status": frappe.db.get_value("Rental Order", name, "status")}


@frappe.whitelist()
def cancel_preview(name: str, by: str = "customer"):
	return _order(name, "read").cancellation_preview(_by(by))


@frappe.whitelist()
def handover_form(order_name: str, handover_type: str = "Check-out") -> dict:
	"""Units a handover of this order can cover, with the checks to tick."""
	doc = _order(order_name, "read")
	if handover_type not in (handover_service.OUT, handover_service.BACK):
		frappe.throw(_("Choose check-out or return"))
	units = [
		{"rental_unit": r.rental_unit, "rental_item": r.rental_item, "handed_over_on": r.handed_over_on}
		for r in doc.lines
		if r.rental_unit and (r.returned_on is None if handover_type == "Return" else not r.handed_over_on)
	]
	checks = frappe.get_all(
		"Rental Type Checklist Item",
		filters={"parent": doc.rental_type, "parenttype": "Rental Type"},
		fields=["check", "applies_to"],
		order_by="idx asc",
	)
	checks = [c.check for c in checks if c.applies_to in (None, "", "Both", handover_type)]
	return {"order": doc.name, "customer": doc.customer_name, "units": units, "checks": checks}


@frappe.whitelist()
def handover(
	order_name: str,
	handover_type: str,
	units: str | list,
	checks: str | list | None = None,
	signed_by: str | None = None,
	signature: str | None = None,
	notes: str | None = None,
) -> dict:
	"""Create and complete a handover. `units` rows: rental_unit, condition, meter_reading, notes."""
	frappe.has_permission("Rental Handover", "create", throw=True)
	_order(order_name)  # a handover changes the order: the user must be allowed to write it
	units, checks = frappe.parse_json(units) or [], frappe.parse_json(checks) or []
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


@frappe.whitelist()
def inbox() -> dict:
	"""Everything waiting for a decision: approval requests, unapproved charges and unfilled line requests."""
	_read("Rental Order")
	charges = frappe.get_list(
		"Rental Billable Event",
		filters={"status": "Pending", "approved": 0},
		fields=["name", "rental_order", "event_type", "amount", "description", "event_date"],
		order_by="creation asc",
		limit=200,
	)
	return {
		"approvals": approvals.pending() if frappe.has_permission("Rental Approval Request", "read") else [],
		"charges": charges,
		"unfilled": lines.unfilled()[:200],
	}


@frappe.whitelist()
def inbox_decide(kind: str, name: str, approve: bool | int = 1, note: str | None = None) -> dict:
	approve = bool(cint(approve))
	if kind == "approval":
		return approvals.decide(name, approve, note)
	if kind == "charge":
		doc = frappe.get_doc("Rental Billable Event", name)
		doc.check_permission("write")
		if not approvals.is_approver():
			frappe.throw(_("Someone with approval rights must decide this charge"), frappe.PermissionError)
		if doc.status != "Pending":
			frappe.throw(_("This charge is already {0}").format(_(doc.status)))
		if approve:
			doc.approved = 1
		else:
			doc.status = "Cancelled"
		doc.save()
		return {"name": name, "status": doc.status}
	frappe.throw(_("Unknown kind"))


@frappe.whitelist()
def assign_unit(order_name: str, row_key: str, unit: str) -> dict:
	_order(order_name).assign_unit(row_key, unit)
	return {"name": order_name}


@frappe.whitelist()
def reports_hub() -> dict:
	"""Script reports the user may run, plus the numbers on the Rental workspace cards."""
	_read("Rental Order")
	available = [
		r for r in REPORTS if frappe.db.exists("Report", r) and frappe.has_permission("Report", "read", doc=r)
	]
	return {"reports": available, "cards": reports.kpis()}


@frappe.whitelist()
def catalogue(q: str | None = None) -> dict:
	_read("Rental Item")
	like = f"%{(q or '').strip()}%"
	items = frappe.get_list(
		"Rental Item",
		or_filters=[["name", "like", like], ["item_name", "like", like]],
		fields=["name", "item_name", "rental_type", "location"],
		order_by="item_name asc",
		limit=200,
	)
	units = frappe.get_list(
		"Rental Unit",
		or_filters=[["name", "like", like], ["unit_name", "like", like]],
		fields=["name", "unit_name", "rental_item", "rental_type", "status", "location"],
		order_by="unit_name asc",
		limit=300,
	)
	return {"items": items, "units": units}


@frappe.whitelist()
def visits(status: str | None = None) -> list[dict]:
	"""Service visits: Tasks linked to a rental order."""
	frappe.has_permission("Task", "read", throw=True)
	filters = {"rental_order": ["is", "set"]}
	if status:
		filters["status"] = status
	return frappe.get_list(
		"Task",
		filters=filters,
		fields=["name", "subject", "status", "exp_start_date", "rental_order", "rental_unit", "visit_kind"],
		order_by="exp_start_date asc",
		limit=200,
	)


LINKABLE = ("Customer", "Rental Item", "Rental Unit", "Rental Type", "Location")


@frappe.whitelist()
def search_link(doctype: str, txt: str = "", rental_item: str | None = None) -> list[dict]:
	"""Options for a LinkPicker: [{value, label}]."""
	if doctype not in LINKABLE:
		frappe.throw(_("Not allowed"), frappe.PermissionError)
	frappe.has_permission(doctype, "read", throw=True)
	title = frappe.get_meta(doctype).title_field
	filters = {"rental_item": rental_item} if rental_item and doctype == "Rental Unit" else {}
	rows = frappe.get_list(
		doctype,
		filters=filters,
		or_filters=[["name", "like", f"%{txt}%"], *([[title, "like", f"%{txt}%"]] if title else [])],
		fields=["name", *([title] if title else [])],
		limit=20,
	)
	return [{"value": r.name, "label": r.get(title) or r.name} for r in rows]
