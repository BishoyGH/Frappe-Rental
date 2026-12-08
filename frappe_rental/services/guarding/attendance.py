"""Guard attendance and the coverage board (F279)."""

import frappe
from frappe import _
from frappe.utils import (
	add_to_date,
	cint,
	flt,
	get_datetime,
	getdate,
	now_datetime,
	nowdate,
)

from frappe_rental.services.guarding.guarding import (
	ABSENT_AFTER_MINUTES,
	EARLY_CHECK_IN_MINUTES,
	LATE_GRACE_MINUTES,
	required,
	shift_types,
)
from frappe_rental.services.operations import events


# ---------------------------------------------------------------- attendance (F279)
def from_epoch_ms(ms):
	"""A phone's click time (milliseconds since 1970 UTC) as site-time, so an offline check-in keeps its real time."""
	import datetime
	import zoneinfo

	utc = datetime.datetime.fromtimestamp(cint(ms) / 1000, tz=datetime.UTC)
	return utc.astimezone(zoneinfo.ZoneInfo(frappe.utils.get_system_timezone())).replace(tzinfo=None)


def check_in(shift: str, when=None) -> dict:
	doc = frappe.get_doc("Rental Shift", shift)
	if doc.status in ("Checked in", "Done"):
		return {"status": doc.status, "late_minutes": doc.late_minutes}  # safe to repeat (offline queue)
	if doc.status != "Planned" or not doc.guard:
		frappe.throw(_("This shift has no guard to check in"))
	when = get_datetime(when) if when else now_datetime()
	if (get_datetime(doc.starts_at) - when).total_seconds() > EARLY_CHECK_IN_MINUTES * 60:
		frappe.throw(
			_("Too early. Check in from {0} minutes before the shift.").format(EARLY_CHECK_IN_MINUTES)
		)
	doc.check_in = when
	doc.late_minutes = max(0, int((when - get_datetime(doc.starts_at)).total_seconds() // 60))
	doc.status = "Checked in"
	doc.save()
	return {
		"status": doc.status,
		"late_minutes": doc.late_minutes,
		"late": doc.late_minutes > LATE_GRACE_MINUTES,
	}


def check_out(shift: str, when=None, log: str | None = None) -> dict:
	"""Hand the post over: closes the shift and records the post log (visitors, rounds, anything for the next guard)."""
	doc = frappe.get_doc("Rental Shift", shift)
	if doc.status == "Done":
		return {"status": "Done"}
	if doc.status != "Checked in":
		frappe.throw(_("Check in before checking out"))
	doc.check_out = get_datetime(when) if when else now_datetime()
	if log:
		doc.post_log = ((doc.post_log or "") + "\n" + log).strip()
	doc.status = "Done"
	doc.save()
	log_hours(doc.name)
	return {"status": "Done"}


def log_hours(shift: str) -> str | None:
	"""Write the attendance hours of a finished shift to the guard's native Timesheet (F321).

	Needs an Employee on the guard. Safe to run twice: a shift keeps the Timesheet it made. Returns its name.
	"""
	doc = frappe.get_doc("Rental Shift", shift)
	if doc.timesheet:
		return doc.timesheet
	if doc.status != "Done" or not (doc.guard and doc.check_in and doc.check_out):
		return None
	employee = frappe.db.get_value("Rental Guard", doc.guard, "employee")
	if not employee:
		return None
	start, end = get_datetime(doc.check_in), get_datetime(doc.check_out)
	if end <= start:
		return None
	post = frappe.db.get_value("Rental Post", doc.post, ["post_name", "customer", "contract"], as_dict=True)
	company = (
		frappe.db.get_value("Rental Contract", post.contract, "company") if post.contract else None
	) or frappe.db.get_single_value("Rental Settings", "default_company")
	from frappe_rental.services.contracts import time_entry

	ts = frappe.get_doc(
		{
			"doctype": "Timesheet",
			"company": company,
			"employee": employee,
			"customer": post.customer,
			"note": _("Guarding {0}, shift {1}").format(post.post_name, doc.name),
			"time_logs": [
				{
					"activity_type": time_entry.activity_type(),
					"from_time": start,
					"to_time": end,
					"hours": flt((end - start).total_seconds() / 3600, 3),
					"description": _("{0} shift at {1}").format(_(doc.shift_type), post.post_name),
				}
			],
		}
	)
	ts.flags.ignore_permissions = True  # system record of attendance the guard already made
	ts.insert()
	ts.submit()
	frappe.db.set_value("Rental Shift", shift, "timesheet", ts.name, update_modified=False)
	return ts.name


def mark_absent() -> int:
	"""Hourly: a planned shift nobody checked in to becomes Absent and raises an alert."""
	cutoff = add_to_date(now_datetime(), minutes=-ABSENT_AFTER_MINUTES)
	count = 0
	for name in frappe.get_all(
		"Rental Shift",
		filters={"status": "Planned", "guard": ["is", "set"], "starts_at": ["<", cutoff]},
		pluck="name",
	):
		doc = frappe.get_doc("Rental Shift", name)
		doc.status = "Absent"
		doc.save()
		events.emit("guard_absent", doc)
		count += 1
	return count


# ---------------------------------------------------------------- coverage board
def coverage(post: str, day) -> list[dict]:
	doc = frappe.get_doc("Rental Post", post)
	out = []
	for stype in shift_types(doc):
		shifts = frappe.get_all(
			"Rental Shift",
			filters={
				"post": post,
				"shift_date": getdate(day),
				"shift_type": stype,
				"status": ["!=", "Cancelled"],
			},
			fields=[
				"name",
				"guard",
				"status",
				"late_minutes",
				"replaces",
				"check_in",
				"check_out",
				"post_log",
			],
			order_by="creation",
		)
		for s in shifts:
			s["guard_name"] = s.guard and frappe.db.get_value("Rental Guard", s.guard, "guard_name")
		need = required(doc, stype)
		filled = sum(1 for s in shifts if s.guard and s.status != "Absent")
		out.append(
			{
				"shift_type": stype,
				"required": need,
				"filled": filled,
				"shortfall": max(need - filled, 0),
				"shifts": shifts,
			}
		)
	return out


def board(day=None) -> list[dict]:
	day = getdate(day or nowdate())
	return [
		{
			"post": p.name,
			"post_name": p.post_name,
			"customer": p.customer,
			"contract": p.contract,
			"shift_hours": p.shift_hours,
			"instructions": p.instructions,
			"equipment": p.equipment,
			"coverage": coverage(p.name, day),
		}
		for p in frappe.get_all(
			"Rental Post",
			filters={"status": "Active"},
			fields=["name", "post_name", "customer", "contract", "shift_hours", "instructions", "equipment"],
			order_by="post_name",
		)
	]
