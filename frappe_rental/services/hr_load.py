"""ERPNext HR link: staff schedule against handover load (F155).

For each day, the handovers due (confirmed bookings that start, check-outs, or end, returns) are set against the
staff who can do them: active Employees whose linked User holds a rental staff role, minus those on a holiday (the
Employee's or the Company's Holiday List), an approved Leave Application, or without a Shift Assignment on a day when
shifts are in use. One person can do ``Rental Settings.handovers_per_staff_per_day`` handovers a day (default 8); a
day needing more people than are available is flagged ``overloaded`` with the number of people short.

Leave Application and Shift Assignment live in the separate HR app; they are used only when it is installed (checked
by feature, per doctype), so the page works on a plain ERPNext site too.
"""

import math

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate

STAFF_ROLES = ("Rental Agent", "Rental Manager")
MAX_DAYS = 62


def _has(doctype: str) -> bool:
	return bool(frappe.db.exists("DocType", doctype))


def per_staff() -> int:
	return max(cint(frappe.db.get_single_value("Rental Settings", "handovers_per_staff_per_day")) or 8, 1)


def staff_employees(company: str | None = None) -> list[dict]:
	users = frappe.get_all(
		"Has Role", filters={"role": ["in", STAFF_ROLES], "parenttype": "User"}, pluck="parent"
	)
	if not users:
		return []
	filters = {"status": "Active", "user_id": ["in", list(set(users))]}
	if company:
		filters["company"] = company
	return frappe.get_all(
		"Employee", filters, ["name", "employee_name", "user_id", "company", "holiday_list"]
	)


def _holiday_dates(holiday_list: str | None, start, end) -> set:
	if not holiday_list:
		return set()
	return {
		getdate(d)
		for d in frappe.get_all(
			"Holiday",
			{"parent": holiday_list, "holiday_date": ["between", [start, end]]},
			pluck="holiday_date",
		)
	}


def _leave(start, end) -> dict[str, set]:
	out: dict[str, set] = {}
	if not _has("Leave Application"):
		return out
	for row in frappe.get_all(
		"Leave Application",
		filters={"status": "Approved", "docstatus": 1, "from_date": ["<=", end], "to_date": [">=", start]},
		fields=["employee", "from_date", "to_date"],
	):
		day = getdate(row.from_date)
		while day <= getdate(row.to_date):
			out.setdefault(row.employee, set()).add(day)
			day = getdate(add_days(day, 1))
	return out


def _shifts(start, end) -> dict[str, set] | None:
	"""Employee -> days with a shift, or None when the site does not use shifts in this window."""
	if not _has("Shift Assignment"):
		return None
	rows = frappe.get_all(
		"Shift Assignment",
		filters={"docstatus": 1, "status": "Active", "start_date": ["<=", end]},
		fields=["employee", "start_date", "end_date"],
	)
	rows = [r for r in rows if not r.end_date or getdate(r.end_date) >= getdate(start)]
	if not rows:
		return None
	out: dict[str, set] = {}
	for r in rows:
		day = max(getdate(r.start_date), getdate(start))
		last = min(getdate(r.end_date), getdate(end)) if r.end_date else getdate(end)
		while day <= last:
			out.setdefault(r.employee, set()).add(day)
			day = getdate(add_days(day, 1))
	return out


def handovers_due(start, end) -> dict:
	"""Per day: handovers due, split into check-outs and returns."""
	days: dict = {}
	for field, key in (("from_datetime", "checkouts"), ("to_datetime", "returns")):
		for row in frappe.db.sql(
			f"select date({field}) as day, count(*) as n from `tabRental Booking` "
			f"where docstatus = 1 and date({field}) between %s and %s group by date({field})",
			(start, end),
			as_dict=True,
		):
			days.setdefault(getdate(row.day), {"checkouts": 0, "returns": 0})[key] = cint(row.n)
	return days


def schedule_vs_load(from_date=None, days: int = 14, company: str | None = None) -> dict:
	if not frappe.has_permission("Rental Handover", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	start = getdate(from_date or frappe.utils.nowdate())
	days = min(max(cint(days) or 14, 1), MAX_DAYS)
	end = getdate(add_days(start, days - 1))
	staff = staff_employees(company)
	company_lists: dict = {}
	leave, shifts = _leave(start, end), _shifts(start, end)
	holidays = {}
	for e in staff:
		key = e.holiday_list or company_lists.setdefault(
			e.company, frappe.db.get_value("Company", e.company, "default_holiday_list")
		)
		holidays[e.name] = _holiday_dates(key, start, end)
	due = handovers_due(start, end)
	capacity = per_staff()
	out = []
	for i in range(days):
		day = getdate(add_days(start, i))
		on_duty = [
			e
			for e in staff
			if day not in holidays.get(e.name, set())
			and day not in leave.get(e.name, set())
			and (shifts is None or day in shifts.get(e.name, set()))
		]
		d = due.get(day, {"checkouts": 0, "returns": 0})
		total = d["checkouts"] + d["returns"]
		needed = math.ceil(total / capacity) if total else 0
		out.append(
			{
				"date": str(day),
				"checkouts": d["checkouts"],
				"returns": d["returns"],
				"handovers": total,
				"staff": len(on_duty),
				"needed": needed,
				"short": max(needed - len(on_duty), 0),
				"overloaded": needed > len(on_duty),
				"on_duty": [e.employee_name for e in on_duty],
			}
		)
	return {
		"per_staff": capacity,
		"staff_linked": len(staff),
		"uses_shifts": shifts is not None,
		"uses_leave": _has("Leave Application"),
		"days": out,
	}
