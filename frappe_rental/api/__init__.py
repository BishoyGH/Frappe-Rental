"""Whitelisted methods of the staff app that are not bound to one document. Order and handover
methods live on the Rental Order and Rental Handover controllers. Each one checks permission, validates input and calls a service."""

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime, now_datetime

from frappe_rental.services.contracts import approvals
from frappe_rental.services.core import search as unit_search
from frappe_rental.services.operations import reports
from frappe_rental.services.orders import lines

LIVE = ("Hold", "Confirmed", "Active")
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
