"""Public REST API v1 (F148). Callers send ``X-Rental-Api-Key``; see website/src/content/docs/reference/api.md and ``v1.openapi``.

Every call runs as the user the key was made for, inside that user's permissions, and is metered.
"""

import json

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, flt

from frappe_rental.services.core import booking_views, lifecycle, public_site
from frappe_rental.services.core import search as search_service
from frappe_rental.services.setup import api_gateway, api_keys, openapi
from frappe_rental.services.setup.idempotency import idempotent

IP_LIMIT = 600  # per IP per minute, on top of each key's own limit
MAX_PAGE = 100

S, A = openapi.schema, openapi.array
BOOKING_PROPS = dict(
	name="string",
	customer="string",
	status="string",
	rental_type="string",
	from_datetime="datetime",
	to_datetime="datetime",
	grand_total="number",
	currency="string",
	hold_expires_on="datetime?",
)
BOOKING = S(**BOOKING_PROPS)
BOOKING_FIELDS = [
	"name",
	"customer",
	"status",
	"rental_type",
	"from_datetime",
	"to_datetime",
	"grand_total",
	"currency",
	"hold_expires_on",
]


def _page(page_length) -> int:
	return max(1, min(cint(page_length) or 20, MAX_PAGE))


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=IP_LIMIT, seconds=60)
def openapi_spec() -> dict:
	"""The OpenAPI 3.1 description of this API. No key needed."""
	return openapi.build()


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=IP_LIMIT, seconds=60)
@api_gateway.endpoint(
	"catalogue:read",
	methods=["GET"],
	returns=S(
		items=A(
			S(
				name="string",
				item_name="string",
				rental_type="string",
				location="string?",
				capacity_people="integer?",
				price="number?",
				currency="string?",
			)
		),
		more="boolean?",
	),
)
def catalogue(
	rental_type: str | None = None,
	location: str | None = None,
	qty: float = 1,
	from_datetime: str | None = None,
	to_datetime: str | None = None,
	start: int = 0,
) -> dict:
	"""List published items. With dates, only items with a free unit and their price for the period."""
	out = public_site.list_items(rental_type, location, qty, from_datetime, to_datetime, cint(start))
	out["items"] = [
		{
			k: row.get(k)
			for k in ("name", "item_name", "rental_type", "location", "capacity_people", "price", "currency")
		}
		for row in out.get("items", [])
	]
	return out


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=IP_LIMIT, seconds=60)
@api_gateway.endpoint(
	"availability:read",
	methods=["GET"],
	returns=A(
		S(
			rental_unit="string",
			unit_name="string?",
			rental_item="string",
			item_name="string?",
			rental_type="string",
			location="string?",
			free_qty="number?",
			price="number?",
			currency="string?",
		)
	),
)
def availability(
	from_datetime: str,
	to_datetime: str,
	rental_type: str | None = None,
	rental_item: str | None = None,
	qty: float = 1,
	location: str | None = None,
	limit: int = 50,
) -> list[dict]:
	"""Free units for a period, cheapest first, with the price per item."""
	if not frappe.has_permission("Rental Unit", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return search_service.search(
		from_datetime,
		to_datetime,
		rental_type=rental_type,
		rental_item=rental_item,
		qty=flt(qty) or 1,
		location=location,
		limit=_page(limit),
	)


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=IP_LIMIT, seconds=60)
@api_gateway.endpoint("bookings:read", methods=["GET"], returns=S(bookings=A(BOOKING), more="boolean"))
def bookings(
	status: str | None = None, customer: str | None = None, start: int = 0, page_length: int = 20
) -> dict:
	"""List bookings the key's user may read, newest first."""
	filters = {}
	if status:
		filters["status"] = status
	if customer:
		filters["customer"] = customer
	size = _page(page_length)
	rows = frappe.get_list(
		"Rental Booking",
		filters=filters,
		fields=BOOKING_FIELDS,
		order_by="modified desc",
		limit_start=max(0, cint(start)),
		limit=size + 1,
	)
	return {"bookings": rows[:size], "more": len(rows) > size}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=IP_LIMIT, seconds=60)
@api_gateway.endpoint(
	"bookings:read",
	methods=["GET"],
	returns=S(**BOOKING_PROPS, lines=A(S(rental_item="string", rental_unit="string?", qty="number?"))),
)
def booking(name: str) -> dict:
	"""One booking with its lines."""
	doc = frappe.get_doc("Rental Booking", name)
	doc.check_permission("read")
	out = {k: doc.get(k) for k in BOOKING_FIELDS}
	out["lines"] = [{k: ln.get(k) for k in ("rental_item", "rental_unit", "qty")} for ln in doc.lines]
	return out


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=IP_LIMIT, seconds=60)
@api_gateway.endpoint(
	"bookings:write",
	methods=["POST"],
	returns=S(name="string", status="string", hold_expires_on="datetime?"),
	params={
		"items": A(S(rental_item="string", qty="number?")),
	},
)
@idempotent
def create_booking(
	customer: str,
	rental_type: str,
	from_datetime: str,
	to_datetime: str,
	items: str | list,
	hold: int = 0,
	idempotency_key: str | None = None,
) -> dict:
	"""Create a draft booking, or a held one with ``hold=1``. Send an ``Idempotency-Key`` header to make retries safe."""
	if not frappe.has_permission("Rental Booking", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	lines = json.loads(items) if isinstance(items, str) else items
	if not isinstance(lines, list) or not all(isinstance(i, dict) for i in lines):
		frappe.throw(_("Items must be a list of {rental_item, qty}"))
	name = booking_views.create_booking(
		{
			"customer": customer,
			"rental_type": rental_type,
			"from_datetime": from_datetime,
			"to_datetime": to_datetime,
			"source": "API",
			"lines": [{"rental_item": i.get("rental_item"), "qty": i.get("qty")} for i in lines],
		}
	)
	doc = frappe.get_doc("Rental Booking", name)
	if cint(hold):
		lifecycle.place_hold(doc)
	return {"name": doc.name, "status": doc.status, "hold_expires_on": doc.hold_expires_on}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=IP_LIMIT, seconds=60)
@api_gateway.endpoint(
	None,
	methods=["GET"],
	returns=S(key="string", usage=A(S(day="date", calls="integer", denied="integer"))),
	tag="Account",
)
def usage(days: int = 30) -> dict:
	"""Your own call counts per day for this key."""
	key = frappe.local.rental_api_key
	return {"key": key, "usage": api_keys.usage(key, cint(days) or 30)}
