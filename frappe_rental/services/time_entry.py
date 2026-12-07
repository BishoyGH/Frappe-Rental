"""Time entry for staff and providers (F252) and the start/stop timer (F253).

`log` creates an ERPNext Timesheet on the booking's rental Project (made on first use), billable at
the rate rule's hourly rate (F254). With approval on (F255) a provider's hours stay Draft and
Pending for a manager; otherwise, and for managers, the Timesheet is submitted at once and billed
by the Timesheet hook. `totals` gives the day's and the week's hours. The timer keeps one Rental
Timer per user (its name is the user, so a second start cannot run); stopping it logs the elapsed
time with `log`.
"""

from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, flt, get_datetime, getdate, now_datetime

from frappe_rental.services import metering, project_asset, provider, timesheets, visit_parts

ACTIVITY = "Rental visit"
STATUS_OF = {0: "Draft", 1: "Submitted", 2: "Cancelled"}


def may_log(booking: str, user: str | None = None) -> bool:
	user = user or frappe.session.user
	if timesheets.is_manager(user) or frappe.has_permission("Rental Booking", "read", booking, user=user):
		return True
	units = set(provider.provider_units(user))
	lines = set(frappe.get_all("Rental Booking Line", filters={"parent": booking}, pluck="rental_unit"))
	return bool(units & lines)


def _check(booking: str) -> None:
	if not booking or not frappe.db.exists("Rental Booking", booking) or not may_log(booking):
		frappe.throw(_("Booking not found"), frappe.DoesNotExistError)


def my_bookings() -> list[dict]:
	"""Bookings the user can log hours on: their own provider bookings, or all live ones for staff."""
	if timesheets.is_manager() or frappe.has_permission("Rental Booking", "read"):
		rows = frappe.get_all(
			"Rental Booking",
			filters={"docstatus": 1, "status": ["in", ["Confirmed", "Checked Out", "Returned"]]},
			fields=["name", "customer", "from_datetime", "rental_contract"],
			order_by="from_datetime desc",
			limit=100,
		)
	else:
		rows = provider.my_schedule(frappe.session.user, add_days(getdate(), -60), add_days(getdate(), 60))
		rows = [
			{**r, "rental_contract": frappe.db.get_value("Rental Booking", r.name, "rental_contract")}
			for r in rows
		]
	for r in rows:
		r["customer_name"] = frappe.db.get_value("Customer", r["customer"], "customer_name") or r["customer"]
		r["balance"] = timesheets.balance(r["rental_contract"]) if r.get("rental_contract") else []
	return rows


def activity_type() -> str:
	"""The Activity Type of rental work, made on first use (also used for guard Timesheets, F321)."""
	return _activity_type()


def _activity_type() -> str:
	if not frappe.db.exists("Activity Type", ACTIVITY):
		frappe.get_doc({"doctype": "Activity Type", "activity_type": ACTIVITY}).insert(
			ignore_permissions=True  # system-made activity for rental time logs
		)
	return ACTIVITY


def _clear_of_entries(start: datetime, end: datetime) -> tuple[datetime, datetime]:
	"""Move an interval to just after the user's entries that overlap it (ERPNext refuses overlapping timesheets).

	A timer runs in real time, while manual entries are laid out from 9:00, so the two can collide.
	"""
	names = frappe.get_all(
		"Timesheet", filters={"user": frappe.session.user, "docstatus": ["<", 2]}, pluck="name", limit=2000
	)
	if not names:
		return start, end
	ends = frappe.get_all(
		"Timesheet Detail",
		filters={"parent": ["in", names], "from_time": ["<", end], "to_time": [">", start]},
		pluck="to_time",
	)
	if not ends:
		return start, end
	new_start = max(get_datetime(e) for e in ends)
	return new_start, new_start + (end - start)


def _next_start(day) -> datetime:
	"""9:00, or the end of the user's last entry that day, so entries never overlap (ERPNext refuses)."""
	start = datetime.combine(day, datetime.min.time()) + timedelta(hours=9)
	names = frappe.get_all(
		"Timesheet", filters={"user": frappe.session.user, "docstatus": ["<", 2]}, pluck="name", limit=2000
	)
	if names:
		ends = frappe.get_all(
			"Timesheet Detail",
			filters={
				"parent": ["in", names],
				"from_time": ["between", [f"{day} 00:00:00", f"{day} 23:59:59"]],
			},
			pluck="to_time",
		)
		if ends:
			start = max(start, *[get_datetime(e) for e in ends])
	return start


def may_log_contract(contract: str, user: str | None = None) -> bool:
	user = user or frappe.session.user
	return bool(
		contract
		and frappe.db.exists("Rental Contract", contract)
		and (
			timesheets.is_manager(user)
			or frappe.has_permission("Rental Contract", "read", contract, user=user)
		)
	)


def my_contracts() -> list[dict]:
	"""Active contracts the user can log hours on without choosing a booking (staff only)."""
	if not (timesheets.is_manager() or frappe.has_permission("Rental Contract", "read")):
		return []
	rows = frappe.get_all(
		"Rental Contract",
		filters={"status": "Active"},
		fields=["name", "customer"],
		order_by="modified desc",
		limit=100,
	)
	for r in rows:
		r["customer_name"] = frappe.db.get_value("Customer", r["customer"], "customer_name") or r["customer"]
		r["balance"] = timesheets.balance(r["name"])
	return rows


def log(
	booking=None,
	hours=None,
	day=None,
	from_time=None,
	to_time=None,
	note=None,
	parts=None,
	contract=None,
	readings=None,
	visit=None,
) -> dict:
	"""Log hours on a booking, or on a contract alone when no booking is given (billed to the contract).

	``readings`` (meter and reading pairs, F269) are recorded in the same step and keep this entry and the
	``visit`` as their source. Billing stays apart: the hours bill from the Timesheet, extra use from the readings.
	"""
	if booking:
		_check(booking)
	elif not may_log_contract(contract):
		frappe.throw(_("Choose a booking or a contract"), frappe.DoesNotExistError)
	if from_time and to_time:
		start, end = get_datetime(from_time), get_datetime(to_time)
	else:
		hours = flt(hours, 3)
		start = _next_start(getdate(day or now_datetime()))
		end = start + timedelta(hours=hours)
	hours = flt((end - start).total_seconds() / 3600, 3)
	if hours <= 0:
		frappe.throw(_("Hours must be more than zero"))
	if hours > 24:
		frappe.throw(_("One entry cannot be longer than 24 hours"))
	if booking:
		doc = frappe.get_doc("Rental Booking", booking)
		if doc.docstatus != 1:
			frappe.throw(_("Log hours on a submitted booking"))
		project = provider.ensure_project(doc, force=True)
		rule = timesheets.rate_rule(booking)
	else:
		if parts:
			frappe.throw(_("Parts are added to a booking"))
		doc = frappe.get_doc("Rental Contract", contract)
		if doc.status != "Active":
			frappe.throw(_("Log hours on an active contract"))
		project = project_asset.ensure_project(doc)
		rule = timesheets.rate_rule(None, contract=contract)
	employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
	ts = frappe.get_doc(
		{
			"doctype": "Timesheet",
			"company": doc.company,
			"customer": doc.customer,
			"employee": employee,
			"note": note,
			"time_logs": [
				{
					"activity_type": _activity_type() if employee else None,
					"project": project,
					"from_time": start,
					"to_time": end,
					"hours": hours,
					"is_billable": 1,
					"billing_hours": hours,
					"billing_rate": flt(rule.hourly_rate) if rule else 0,
					"description": note,
				}
			],
		}
	)
	needs_approval = timesheets.approval_required() and not timesheets.is_manager()
	if needs_approval:
		ts.rental_approval = "Pending"
	ts.flags.ignore_permissions = True  # permission checked above for this booking or contract
	ts.insert()
	for part in parts or []:  # issued when the Timesheet is submitted (F258)
		if part.get("item_code") and flt(part.get("qty")):
			visit_parts.add(
				booking,
				part["item_code"],
				part["qty"],
				part.get("warehouse"),
				timesheet=ts.name,
				visit_date=getdate(start),
				ignore_permissions=True,  # booking checked by `_check`; providers have no desk rights
			)
	for r in readings or []:
		if r.get("meter") and r.get("reading") not in (None, ""):
			metering.record(
				_reading_booking(booking, contract, r["meter"]),
				frappe.db.get_value("Rental Meter", r["meter"], "rental_unit"),
				r["reading"],
				"Interim",
				start,
				meter=r["meter"],
				timesheet=ts.name,
				visit=visit if visit and frappe.db.exists("Rental Contract Visit", visit) else None,
				ignore_permissions=True,  # booking or contract checked above; providers have no desk rights
			)
	if not needs_approval:
		ts.submit()
	return {
		"name": ts.name,
		"hours": hours,
		"status": "Pending approval" if needs_approval else "Submitted",
		"approval": ts.get("rental_approval") or "",
	}


def _reading_booking(booking, contract, meter: str) -> str:
	"""The booking a reading belongs to: the one being worked on, or the contract's live booking of that unit."""
	unit = frappe.db.get_value("Rental Meter", meter, "rental_unit")
	if not unit:
		frappe.throw(_("Meter not found"), frappe.DoesNotExistError)
	if booking:
		return booking
	rows = frappe.db.sql(
		"""select b.name from `tabRental Booking` b join `tabRental Booking Line` l on l.parent=b.name
		where b.rental_contract=%s and b.docstatus=1 and l.rental_unit=%s and b.status in ('Confirmed', 'Checked Out')
		order by b.from_datetime desc limit 1""",
		(contract, unit),
	)
	if not rows:
		frappe.throw(_("Meter {0} is not on a live booking of this contract").format(meter))
	return rows[0][0]


def meters_for(booking=None, contract=None) -> list[dict]:
	"""Active meters on the units of a booking, or of a contract's live bookings, with the last reading."""
	if booking:
		_check(booking)
		units = frappe.get_all("Rental Booking Line", filters={"parent": booking}, pluck="rental_unit")
	elif may_log_contract(contract):
		units = [
			r[0]
			for r in frappe.db.sql(
				"""select distinct l.rental_unit from `tabRental Booking Line` l join `tabRental Booking` b on b.name=l.parent
				where b.rental_contract=%s and b.docstatus=1 and b.status in ('Confirmed', 'Checked Out')""",
				contract,
			)
		]
	else:
		return []
	out = []
	for m in frappe.get_all(
		"Rental Meter",
		filters={"rental_unit": ["in", [u for u in units if u] or [""]], "status": "Active"},
		fields=["name", "meter_label", "rental_unit", "meter_unit"],
	):
		last = metering.last_reading(m.name)
		out.append({**m, "last_reading": last and last.reading})
	return out


def totals(day=None) -> dict:
	"""The session user's hours for a day and its Monday-to-Sunday week, with the week's entries."""
	day = getdate(day or now_datetime())
	monday = add_days(day, -day.weekday())
	sunday = add_days(monday, 6)
	names = frappe.get_all(
		"Timesheet", filters={"owner": frappe.session.user, "docstatus": ["<", 2]}, pluck="name", limit=2000
	)
	rows = []
	if names:
		logs = frappe.get_all(
			"Timesheet Detail",
			filters={
				"parent": ["in", names],
				"from_time": ["between", [f"{monday} 00:00:00", f"{sunday} 23:59:59"]],
			},
			fields=["parent", "from_time", "hours", "project", "description"],
			order_by="from_time desc",
		)
		meta = {
			t.name: t
			for t in frappe.get_all(
				"Timesheet", filters={"name": ["in", names]}, fields=["name", "docstatus", "rental_approval"]
			)
		}
		for log in logs:
			info = (
				frappe.db.get_value(
					"Project", log.project, ["rental_booking", "rental_contract"], as_dict=True
				)
				if log.project
				else None
			)
			if not info or not (info.rental_booking or info.rental_contract):
				continue
			booking = info.rental_booking
			t = meta[log.parent]
			rows.append(
				{
					"timesheet": log.parent,
					"date": getdate(log.from_time),
					"hours": flt(log.hours, 2),
					"rental_booking": booking,
					"rental_contract": info.rental_contract if not booking else None,
					"note": log.description,
					"status": (t.rental_approval or "Draft") if t.docstatus == 0 else STATUS_OF[t.docstatus],
				}
			)
	return {
		"day": day,
		"day_hours": flt(sum(r["hours"] for r in rows if r["date"] == day), 2),
		"week_hours": flt(sum(r["hours"] for r in rows), 2),
		"week_start": monday,
		"entries": rows,
	}


# ---- timer (F253) ------------------------------------------------------------------------------


def timer_status() -> dict | None:
	t = frappe.db.get_value(
		"Rental Timer", frappe.session.user, ["rental_booking", "started_at", "note"], as_dict=True
	)
	if not t:
		return None
	t["elapsed_seconds"] = int((now_datetime() - get_datetime(t.started_at)).total_seconds())
	return t


def timer_start(booking: str, note: str | None = None) -> dict:
	_check(booking)
	if frappe.db.exists("Rental Timer", frappe.session.user):
		frappe.throw(_("A timer is already running. Stop it first."))
	try:
		frappe.get_doc(
			{
				"doctype": "Rental Timer",
				"user": frappe.session.user,
				"rental_booking": booking,
				"started_at": now_datetime(),
				"note": note,
			}
		).insert(ignore_permissions=True)  # permission checked by `_check`; one row per user
	except frappe.DuplicateEntryError:
		frappe.throw(_("A timer is already running. Stop it first."))
	return timer_status()


def timer_stop() -> dict:
	t = frappe.db.get_value(
		"Rental Timer",
		frappe.session.user,
		["rental_booking", "started_at", "note"],
		as_dict=True,
		for_update=True,
	)
	if not t:
		frappe.throw(_("No timer is running"))
	end = now_datetime()
	start = get_datetime(t.started_at)
	if end - start < timedelta(minutes=1):
		end = start + timedelta(minutes=1)  # the shortest entry is one minute
	start, end = _clear_of_entries(start, end)
	result = log(t.rental_booking, from_time=start, to_time=end, note=t.note)
	frappe.delete_doc("Rental Timer", frappe.session.user, ignore_permissions=True, force=True)
	return result


def timer_discard() -> None:
	"""Drop the running timer without logging anything."""
	if frappe.db.exists("Rental Timer", frappe.session.user):
		frappe.delete_doc("Rental Timer", frappe.session.user, ignore_permissions=True, force=True)
