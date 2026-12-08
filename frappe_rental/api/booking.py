import json

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, now_datetime

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.billing import erpnext_sync
from frappe_rental.services.contracts import amendments
from frappe_rental.services.core import booking as booking_service
from frappe_rental.services.core import (
	booking_notes,
	booking_templates,
	booking_views,
	cancellation,
	lifecycle,
)
from frappe_rental.services.setup import recurrence
from frappe_rental.services.setup.idempotency import idempotent

# Create calls: at most this many per IP per minute (frappe.rate_limiter, Redis backed).
CREATE_LIMIT = 60


@frappe.whitelist(methods=["GET", "POST"])
def quote(booking: str | dict) -> dict:
	"""Price a draft booking without saving it. Returns lines, charges and totals."""
	if not frappe.has_permission("Rental Booking", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	data = json.loads(booking) if isinstance(booking, str) else booking
	if not isinstance(data, dict) or not data.get("lines"):
		frappe.throw(_("A booking with at least one line is required"))
	data = {k: v for k, v in data.items() if k not in ("name", "docstatus", "doctype")}
	doc = frappe.get_doc({"doctype": "Rental Booking", **data})
	booking_service.validate_booking(doc)
	booking_service.apply_pricing(doc)
	return {
		"lines": [
			{
				f: line.get(f)
				for f in (
					"rental_item",
					"rental_unit",
					"qty",
					"time_unit",
					"units",
					"rate",
					"discount_amount",
					"amount",
					"applied_rule",
				)
			}
			for line in doc.lines
		],
		"charges": [{"charge": c.charge, "amount": c.amount} for c in doc.charges],
		**{
			f: doc.get(f)
			for f in (
				"currency",
				"net_total",
				"total_taxes",
				"grand_total",
				"deposit_required",
				"quote_currency",
				"exchange_rate",
				"quoted_total",
			)
		},
	}


def _get(name: str, ptype: str):
	if not isinstance(name, str) or not name:
		frappe.throw(_("A booking name is required"))
	doc = frappe.get_doc("Rental Booking", name)
	if not frappe.has_permission("Rental Booking", ptype, doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return doc


def _state(doc) -> dict:
	return {"name": doc.name, "status": doc.status, "hold_expires_on": doc.hold_expires_on}


@frappe.whitelist(methods=["POST"])
def create_hold(name: str) -> dict:
	"""Hold a saved draft booking: reserve its units until the hold expires."""
	doc = _get(name, "write")
	lifecycle.place_hold(doc)
	return _state(doc)


@frappe.whitelist(methods=["POST"])
def confirm(name: str) -> dict:
	"""Confirm (submit) a booking after the deposit, contract and availability guards."""
	doc = _get(name, "submit")
	doc.submit()
	return _state(doc)


@frappe.whitelist(methods=["POST"])
def cancel(name: str, preview: int = 0, by: str = "customer") -> dict:
	"""Cancel a confirmed booking or release a hold. ``preview=1`` returns the refund calculation only."""
	if cint(preview):
		return cancellation_preview(name, by)
	doc = _get(name, "cancel" if frappe.db.get_value("Rental Booking", name, "docstatus") == 1 else "write")
	lifecycle.cancel(doc)
	return _state(doc)


@frappe.whitelist(methods=["POST"])
def make_invoice(name: str, submit: int = 1) -> dict:
	"""Create (or return) the one-off Sales Invoice for a confirmed booking."""
	doc = _get(name, "read")
	if not frappe.has_permission("Sales Invoice", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	invoice = erpnext_sync.make_sales_invoice(doc, submit=bool(int(submit)))
	return {"name": doc.name, "sales_order": doc.sales_order, "sales_invoice": invoice}


def _dict_arg(value, label: str) -> dict:
	data = json.loads(value) if isinstance(value, str) and value else (value or {})
	if not isinstance(data, dict):
		frappe.throw(_("{0} must be an object").format(label))
	return data


def _require_read() -> None:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def get_list(
	filters: str | dict | None = None,
	order_by: str = "creation",
	order: str = "desc",
	start: int = 0,
	page_length: int = 20,
	group_by: str | None = None,
) -> dict:
	"""Bookings list for the staff app: one page of rows, the total, and group counts when asked."""
	_require_read()
	f = _dict_arg(filters, _("Filters"))
	out = booking_views.list_bookings(f, order_by, order, start, page_length)
	if group_by:
		out["groups"] = booking_views.group_counts(group_by, f)
	return out


@frappe.whitelist(methods=["GET", "POST"])
def get_detail(name: str) -> dict:
	"""Everything the booking page shows: fields, lines, totals, linked documents, activity and allowed actions."""
	return booking_views.get_detail(_get(name, "read"))


@frappe.whitelist(methods=["GET", "POST"])
def list_options() -> dict:
	"""Filter and form choices for the staff app."""
	_require_read()
	return booking_views.options()


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=CREATE_LIMIT, seconds=60)
@idempotent
def create(booking: str | dict, hold: int = 0, idempotency_key: str | None = None) -> dict:
	"""Create a draft booking from the staff app, and optionally hold it straight away."""
	if not frappe.has_permission("Rental Booking", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	name = booking_views.create_booking(_dict_arg(booking, _("Booking")))
	doc = frappe.get_doc("Rental Booking", name)
	if int(hold):
		lifecycle.place_hold(doc)
	return _state(doc)


BULK_LIMIT = 100


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60)
def bulk_action(names: str | list, action: str, tag: str | None = None) -> dict:
	"""Run hold, confirm, cancel or tag on many bookings (F020). Each booking is its own unit of work: one that
	fails is rolled back and reported, the others still go through."""
	names = frappe.parse_json(names) if isinstance(names, str) else names
	if not isinstance(names, list) or not names or len(names) > BULK_LIMIT:
		frappe.throw(_("Choose between 1 and {0} bookings").format(BULK_LIMIT))
	steps = {"hold": create_hold, "confirm": confirm, "cancel": cancel}
	if action == "tag":
		if not (tag or "").strip():
			frappe.throw(_("Enter a tag"))
	elif action not in steps:
		frappe.throw(_("Unknown bulk action"))
	done, failed = [], []
	for name in dict.fromkeys(str(n) for n in names):
		frappe.db.savepoint("rental_bulk")
		try:
			if action == "tag":
				_get(name, "write")
				from frappe.desk.doctype.tag.tag import add_tag

				add_tag(tag.strip(), "Rental Booking", name)
			else:
				steps[action](name)
			done.append(name)
		except Exception as e:
			frappe.db.rollback(save_point="rental_bulk")
			failed.append({"name": name, "error": str(e)})
	return {"done": done, "failed": failed}


@frappe.whitelist(methods=["POST"])
@idempotent
def add_note(name: str, text: str, idempotency_key: str | None = None) -> dict:
	"""Internal note on a booking; ``@email`` mentions notify the named users (F011)."""
	return booking_notes.add_note(_get(name, "write"), text)


@frappe.whitelist(methods=["POST"])
def save_template(name: str, template_name: str, description: str | None = None) -> dict:
	"""Keep this booking's items, units and duration as a reusable template (F003)."""
	if not frappe.has_permission("Rental Booking Template", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"template": booking_templates.save_from_booking(_get(name, "read"), template_name, description)}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=CREATE_LIMIT, seconds=60)
@idempotent
def create_from_template(
	template: str, customer: str, from_datetime: str, idempotency_key: str | None = None
) -> dict:
	"""A new draft booking from a template for a customer, starting at ``from_datetime`` (F003)."""
	if not frappe.has_permission("Rental Booking", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	data = booking_templates.booking_data(template, customer, from_datetime)
	data["source"] = "Desk"
	return _state(frappe.get_doc("Rental Booking", booking_views.create_booking(data)))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=CREATE_LIMIT, seconds=60)
@idempotent
def rebook(booking: str, from_datetime: str, to_datetime: str, idempotency_key: str | None = None) -> dict:
	"""Book again: a new draft with the same customer and items on new dates."""
	if not frappe.has_permission("Rental Booking", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	data = booking_views.rebook_data(booking, from_datetime, to_datetime)
	data["source"] = "Desk"
	return _state(frappe.get_doc("Rental Booking", booking_views.create_booking(data)))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=CREATE_LIMIT, seconds=60)
def create_series(
	booking: str | dict, frequency: str, count: int, interval: int = 1, series_id: str | None = None
) -> dict:
	"""Create a weekly or monthly series of draft bookings. Busy occurrences are skipped and reported."""
	if not frappe.has_permission("Rental Booking", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return recurrence.create_series(_dict_arg(booking, _("Booking")), frequency, count, interval, series_id)


@frappe.whitelist(methods=["GET", "POST"])
@rate_limit(limit=20, seconds=60)
def export_list(filters: str | dict | None = None, order_by: str = "creation", order: str = "desc") -> str:
	"""The filtered bookings list as CSV text."""
	_require_read()
	return booking_views.export_csv(_dict_arg(filters, _("Filters")), order_by, order)


LINK_SEARCH = {
	"Customer": ("customer_name", {"disabled": 0}),
	"Rental Item": ("item_name", {}),
	"Rental Unit": ("unit_name", {}),
}


@frappe.whitelist(methods=["GET", "POST"])
def search_link(doctype: str, txt: str = "", rental_item: str | None = None) -> list[dict]:
	"""Options for the create form's pickers. Only the doctypes the form uses, through permission-aware get_list."""
	if doctype not in LINK_SEARCH:
		frappe.throw(_("Search on {0} is not allowed").format(doctype))
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	title, filters = LINK_SEARCH[doctype]
	filters = dict(filters)
	if doctype == "Rental Unit" and rental_item:
		filters["rental_item"] = rental_item
	like = f"%{txt or ''}%"
	rows = frappe.get_list(
		doctype,
		fields=["name", f"{title} as title"],
		filters=filters,
		or_filters=[[doctype, "name", "like", like], [doctype, title, "like", like]],
		order_by="modified desc",
		limit_page_length=20,
	)
	return [{"value": r.name, "label": r.title or r.name} for r in rows]


@frappe.whitelist(methods=["POST"])
def move(name: str, from_datetime: str, to_datetime: str, rental_unit: str | None = None) -> dict:
	"""Move a draft or held booking (calendar drag). Rejected when the target unit or period is taken."""
	from frappe_rental.services.core import timeline

	doc = _get(name, "write")
	timeline.move_booking(doc, from_datetime, to_datetime, rental_unit or None)
	return {**_state(doc), "from_datetime": doc.from_datetime, "to_datetime": doc.to_datetime}


@frappe.whitelist(methods=["GET", "POST"])
def cancellation_preview(name: str, by: str = "customer") -> dict:
	"""What cancelling now would keep, refund or bill, under the booking's cancellation policy."""
	if by not in ("customer", "provider"):
		frappe.throw(_("Cancelled by must be customer or provider"))
	return cancellation.preview(_get(name, "read"), by=by)


@frappe.whitelist(methods=["POST"])
def cancel_with_policy(name: str, by: str = "customer") -> dict:
	"""Cancel a confirmed booking and settle fee, credit note and refund exactly as previewed."""
	if by not in ("customer", "provider"):
		frappe.throw(_("Cancelled by must be customer or provider"))
	doc = _get(name, "cancel")
	result = cancellation.cancel(doc, by=by)
	return {**_state(doc), "cancellation": result}


@frappe.whitelist(methods=["GET", "POST"])
def get(name: str) -> dict:
	"""REST v1 alias of ``get_detail``."""
	return get_detail(name)


def _my_customers(user: str) -> list[str]:
	"""Customers the user may act for: Customer portal users, then contacts linked to a customer."""
	names = set(
		frappe.get_all("Portal User", filters={"parenttype": "Customer", "user": user}, pluck="parent")
	)
	contacts = frappe.get_all("Contact", filters={"user": user}, pluck="name")
	if contacts:
		names |= set(
			frappe.get_all(
				"Dynamic Link",
				filters={"parenttype": "Contact", "parent": ["in", contacts], "link_doctype": "Customer"},
				pluck="link_name",
			)
		)
	return sorted(names)


@frappe.whitelist(methods=["GET", "POST"])
def list_mine(start: int = 0, page_length: int = 20) -> dict:
	"""The signed-in customer's own bookings, newest first."""
	require_signed_in()
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to see your bookings"), frappe.PermissionError)
	customers = _my_customers(frappe.session.user)
	if not customers:
		return {"rows": [], "total": 0}
	filters = {"customer": ["in", customers]}
	fields = ["name", "status", "docstatus", "from_datetime", "to_datetime", "currency", "grand_total"]
	# Scoped to the user's own customers above, so the row filter is the permission check here.
	rows = frappe.get_all(
		"Rental Booking",
		filters=filters,
		fields=fields,
		order_by="from_datetime desc",
		start=cint(start),
		page_length=max(1, min(cint(page_length) or 20, 100)),
	)
	return {"rows": rows, "total": frappe.db.count("Rental Booking", filters)}


@frappe.whitelist(methods=["POST"])
def modify(name: str, from_datetime: str, to_datetime: str, rental_unit: str | None = None) -> dict:
	"""REST v1: change the period or unit of a draft or held booking."""
	return move(name, from_datetime, to_datetime, rental_unit)


def _handover(name: str, handover_type: str, scans, lines, geo: dict | None = None) -> dict:
	booking = _get(name, "read")
	if not frappe.has_permission("Rental Handover", "create") or not frappe.has_permission(
		"Rental Handover", "submit"
	):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	scans = json.loads(scans) if isinstance(scans, str) and scans.strip().startswith("[") else scans
	lines = json.loads(lines) if isinstance(lines, str) and lines else lines
	if isinstance(scans, str):
		scans = [scans] if scans else []
	doc = frappe.get_doc(
		{
			"doctype": "Rental Handover",
			"rental_booking": booking.name,
			"handover_type": handover_type,
			"posted_on": now_datetime(),
		}
	)
	from frappe_rental.services.core import handover

	handover.stamp_location(doc, **(geo or {}))
	for code in scans or []:
		handover.add_scan(doc, str(code))
	for row in lines or []:
		if not isinstance(row, dict):
			frappe.throw(_("Each line must be an object"))
		keep = {
			k: row.get(k) for k in ("rental_unit", "qty", "condition", "meter_reading", "notes") if row.get(k)
		}
		if row.get("fuel_level") not in (None, ""):  # 0 % is a real reading
			keep["fuel_level"] = row["fuel_level"]
		existing = next((ln for ln in doc.lines if ln.rental_unit == keep.get("rental_unit")), None)
		if existing:
			existing.update(keep)
		else:
			doc.append("lines", keep)
	if not doc.lines:
		doc.extend("lines", [{"rental_unit": ln.rental_unit, "qty": ln.qty} for ln in booking.lines])
	doc.insert()
	doc.submit()
	return {"name": doc.name, "booking": booking.name, "handover_type": handover_type, "is_late": doc.is_late}


@frappe.whitelist(methods=["POST"])
@idempotent
def checkout(
	name: str,
	scans=None,
	lines=None,
	latitude=None,
	longitude=None,
	accuracy=None,
	idempotency_key: str | None = None,
) -> dict:
	"""Hand the booked units to the customer. Without scans or lines, every booked unit goes out."""
	geo = {"latitude": latitude, "longitude": longitude, "accuracy": accuracy}
	return _handover(name, "Check-out", scans, lines, geo)


@frappe.whitelist(methods=["POST"])
@idempotent
def checkin(
	name: str,
	scans=None,
	lines=None,
	latitude=None,
	longitude=None,
	accuracy=None,
	idempotency_key: str | None = None,
) -> dict:
	"""Take the units back. Lines may carry ``condition`` (Good, Damaged, Missing) and meter readings."""
	geo = {"latitude": latitude, "longitude": longitude, "accuracy": accuracy}
	return _handover(name, "Return", scans, lines, geo)


@frappe.whitelist(methods=["GET", "POST"])
def amendment_history(booking: str, limit: int = 100) -> list[dict]:
	"""Staff: who changed which field, line or charge of this booking, newest first (F006)."""
	require_signed_in()
	return amendments.history(booking, cint(limit))


@frappe.whitelist(methods=["POST"])
def split_booking(name: str, rows: str | list) -> dict:
	"""Move some lines of a draft or held booking into a new booking (F015)."""
	from frappe_rental.services.core import booking_tools

	rows = json.loads(rows) if isinstance(rows, str) else rows
	if not isinstance(rows, list):
		frappe.throw(_("Choose which lines to move"))
	return booking_tools.split(_get(name, "write"), rows)


@frappe.whitelist(methods=["POST"])
def merge_booking(name: str, source: str) -> dict:
	"""Move every line of another draft or held booking into this one and cancel it (F015)."""
	from frappe_rental.services.core import booking_tools

	return booking_tools.merge(_get(name, "write"), _get(source, "write"))
