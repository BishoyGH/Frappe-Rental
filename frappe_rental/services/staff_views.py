"""Staff views: today board (F094), activity feed (F101), saved filters (F091), role home (F105), unit 360 (F100).

Every list goes through ``frappe.get_list`` so a user only sees what their roles allow. Saved filters live in the
user's own defaults as one JSON value, like the other per-user settings.
"""

import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, now_datetime

MAX_ROWS = 100
MAX_SAVED = 20
FILTER_KEY = "rental_saved_filters"
BOOKING_FIELDS = ["name", "customer", "status", "from_datetime", "to_datetime", "rental_type"]


def _day(as_of):
	day = getdate(as_of or now_datetime())
	return f"{day} 00:00:00", f"{day} 23:59:59"


def today_board(as_of=None) -> dict:
	"""Three columns: arriving today, in house, departing today."""
	start, end = _day(as_of)
	get = frappe.get_list
	from frappe_rental.services import timesheets

	return {
		"unbilled_hours": len(timesheets.unbilled()) if timesheets.is_manager() else 0,
		"arrivals": get(
			"Rental Booking",
			filters={"status": "Confirmed", "from_datetime": ["between", [start, end]]},
			fields=BOOKING_FIELDS,
			order_by="from_datetime",
			limit=MAX_ROWS,
		),
		"in_house": get(
			"Rental Booking",
			filters={"status": "Checked Out"},
			fields=BOOKING_FIELDS,
			order_by="to_datetime",
			limit=MAX_ROWS,
		),
		"departures": get(
			"Rental Booking",
			filters={"status": "Checked Out", "to_datetime": ["between", [start, end]]},
			fields=BOOKING_FIELDS,
			order_by="to_datetime",
			limit=MAX_ROWS,
		),
	}


def activity_feed(event=None, customer=None, days=7, limit=50) -> list[dict]:
	"""Recent rental events, newest first, optionally for one event name or customer."""
	filters = {"creation": [">=", add_days(now_datetime(), -max(1, min(cint(days), 90)))]}
	if event:
		filters["event"] = event
	if customer:
		filters["customer"] = customer
	return frappe.get_list(
		"Rental Event Log",
		filters=filters,
		fields=["name", "event", "reference_doctype", "reference_name", "customer", "creation"],
		order_by="creation desc",
		limit=max(1, min(cint(limit), MAX_ROWS)),
	)


def _saved() -> dict:
	try:
		data = json.loads(frappe.db.get_default(FILTER_KEY, parent=frappe.session.user) or "{}")
	except ValueError:
		return {}
	return data if isinstance(data, dict) else {}


def saved_filters(view: str | None = None) -> dict | list:
	data = _saved()
	return data.get(view, []) if view else data


def save_filter(view: str, name: str, filters: dict) -> list[dict]:
	"""Save (or replace) a named filter for a list view. At most 20 per view."""
	if not view or not str(view).startswith("Rental "):
		frappe.throw(_("Filters can only be saved for Rental lists"))
	name = str(name or "").strip()[:60]
	if not name:
		frappe.throw(_("Give the filter a name"))
	if not isinstance(filters, dict):
		frappe.throw(_("Filters must be an object"))
	data = _saved()
	rows = [r for r in data.get(view, []) if r.get("name") != name]
	rows.append({"name": name, "filters": filters})
	data[view] = rows[-MAX_SAVED:]
	frappe.defaults.set_user_default(FILTER_KEY, json.dumps(data), user=frappe.session.user)
	return data[view]


def delete_filter(view: str, name: str) -> list[dict]:
	data = _saved()
	data[view] = [r for r in data.get(view, []) if r.get("name") != name]
	frappe.defaults.set_user_default(FILTER_KEY, json.dumps(data), user=frappe.session.user)
	return data[view]


HOMES = (
	("Rental Admin", "dashboard", ["dashboard", "reports", "settings"]),
	("Rental Manager", "dashboard", ["dashboard", "calendar", "reports"]),
	("Rental Accountant", "billing", ["billing", "reports"]),
	("Rental Technician", "housekeeping", ["housekeeping", "handovers"]),
	("Rental Agent", "today", ["today", "calendar", "handovers"]),
)


def home_layout() -> dict:
	"""Which screen to open first, by the user's highest role (front desk, manager, technician)."""
	roles = set(frappe.get_roles())
	for role, home, shortcuts in HOMES:
		if role in roles:
			return {"role": role, "home": home, "shortcuts": shortcuts}
	return {"role": None, "home": "dashboard", "shortcuts": ["dashboard"]}


def unit_360(unit: str, days: int = 30) -> dict:
	if not frappe.db.exists("Rental Unit", unit):
		frappe.throw(_("Unit {0} not found").format(unit), frappe.DoesNotExistError)
	if not frappe.has_permission("Rental Unit", "read", unit):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	days = max(1, min(cint(days), 365))
	info = frappe.db.get_value(
		"Rental Unit", unit, ["name", "unit_name", "rental_item", "status", "location"], as_dict=True
	)
	booking_names = frappe.get_all(
		"Rental Booking Line", filters={"rental_unit": unit, "parenttype": "Rental Booking"}, pluck="parent"
	)
	bookings = (
		frappe.get_list(
			"Rental Booking",
			filters={"name": ["in", list(set(booking_names))], "docstatus": ["<", 2]},
			fields=BOOKING_FIELDS,
			order_by="from_datetime desc",
			limit=20,
		)
		if booking_names
		else []
	)
	blocks = frappe.get_list(
		"Rental Block",
		filters={"rental_unit": unit},
		fields=["name", "reason", "from_datetime", "to_datetime"],
		order_by="from_datetime desc",
		limit=20,
	)
	tasks = frappe.get_list(
		"Rental Housekeeping Task",
		filters={"rental_unit": unit},
		fields=["name", "task_type", "status", "due_by"],
		order_by="creation desc",
		limit=20,
	)
	return {
		"unit": info,
		"bookings": bookings,
		"blocks": blocks,
		"housekeeping": tasks,
		"utilisation": utilisation(unit, days),
	}


def utilisation(unit: str, days: int = 30, as_of=None) -> dict:
	"""Share of the last ``days`` days the unit was busy, from the availability cache (hours basis)."""
	end = now_datetime() if as_of is None else frappe.utils.get_datetime(as_of)
	start = frappe.utils.add_to_date(end, days=-days)
	rows = frappe.get_all(
		"Rental Availability Cache",
		filters={"rental_unit": unit, "busy_from": ["<", end]},
		fields=["busy_from", "busy_to"],
	)
	busy = 0.0
	for r in rows:
		a = max(frappe.utils.get_datetime(r.busy_from), start)
		b = min(frappe.utils.get_datetime(r.busy_to), end) if r.busy_to else end
		if b > a:
			busy += (b - a).total_seconds()
	total = (end - start).total_seconds()
	return {"days": days, "busy_hours": round(busy / 3600, 1), "percent": round(100 * busy / total, 1)}
