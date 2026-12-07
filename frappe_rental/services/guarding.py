"""Security guarding (F275 to F283): guards and licences, posts, shift roster, attendance, incidents, equipment.

Plain Python, no HTTP. The DocType controllers only call the ``validate_*`` functions here.

Rules in short:
- A guard can be put on a shift only when active and the licence, training certificate and medical certificate
  all cover the shift date (``problems``). Law 86 of 2015 asks for a trained, medically fit person.
- No two shifts of one guard overlap or come closer than ``MIN_REST_HOURS``, and every guard has one rest day in any seven (``MAX_DAYS_IN_WEEK``).
  Weekly hours above ``OVERTIME_WEEKLY_HOURS`` are not blocked but shown as overtime.
- A shift with no guard is an unfilled slot: it stays on the roster so the shortfall is visible.
- Attendance: check in and out from the guard's phone (the page queues it offline); a shift still unattended
  ``ABSENT_AFTER_MINUTES`` after it started becomes Absent and an alert is raised.
"""

import frappe
from frappe import _
from frappe.utils import (
	add_days,
	add_to_date,
	cint,
	date_diff,
	flt,
	get_datetime,
	getdate,
	now_datetime,
	nowdate,
)

from frappe_rental.services import events

MAX_DAYS_IN_WEEK = 6
MIN_REST_HOURS = 8
OVERTIME_WEEKLY_HOURS = 48
ABSENT_AFTER_MINUTES = 60
EARLY_CHECK_IN_MINUTES = 60
LATE_GRACE_MINUTES = 10
EXPIRY_WARNING_DAYS = 30
ACTIVE_SHIFT = ("Planned", "Checked in", "Done")

# shift type -> start hour, by shift length
PATTERNS = {
	12: {"Day": 7, "Night": 19},
	8: {"Day": 7, "Evening": 15, "Night": 23},
}


# ---------------------------------------------------------------- guards (F276)
def problems(guard: str, on_date) -> list[str]:
	"""Reasons this guard cannot work on ``on_date``. Empty means the guard may be rostered."""
	g = frappe.db.get_value(
		"Rental Guard",
		guard,
		["status", "licence_no", "licence_expiry", "training_expiry", "medical_expiry", "guard_name"],
		as_dict=True,
	)
	if not g:
		return [_("Guard not found")]
	day = getdate(on_date)
	out = []
	if g.status != "Active":
		out.append(_("The guard is {0}").format(_(g.status)))
	for field, label in (
		("licence_expiry", _("Licence")),
		("training_expiry", _("Training certificate")),
		("medical_expiry", _("Medical fitness")),
	):
		value = g.get(field)
		if not value:
			out.append(_("{0} has no date").format(label))
		elif getdate(value) < day:
			out.append(_("{0} expired on {1}").format(label, value))
	return out


def validate_guard(doc) -> None:
	if doc.status == "Left" and outstanding_equipment(doc.name):
		frappe.throw(_("{0} still holds equipment. Take it back first.").format(doc.guard_name))


def expiring(days: int = EXPIRY_WARNING_DAYS) -> list[dict]:
	"""Active guards whose licence, training or medical certificate ends within ``days`` (or already ended)."""
	limit = add_days(nowdate(), cint(days))
	rows = []
	for g in frappe.get_all(
		"Rental Guard",
		filters={"status": "Active"},
		fields=["name", "guard_name", "licence_expiry", "training_expiry", "medical_expiry"],
	):
		for field, label in (
			("licence_expiry", _("Licence")),
			("training_expiry", _("Training certificate")),
			("medical_expiry", _("Medical fitness")),
		):
			if g[field] and getdate(g[field]) <= getdate(limit):
				rows.append(
					{
						"guard": g.name,
						"guard_name": g.guard_name,
						"what": label,
						"field": field,
						"expires_on": g[field],
						"expired": getdate(g[field]) < getdate(nowdate()),
					}
				)
	return sorted(rows, key=lambda r: str(r["expires_on"]))


def licence_alerts() -> int:
	"""Daily: one alert per guard, certificate and end date."""
	fired = 0
	for r in expiring():
		doc = frappe.get_doc("Rental Guard", r["guard"])
		if events.emit("guard_licence_expiring", doc, key=f"{r['field']}:{r['expires_on']}", extra=r):
			fired += 1
	return fired


# ---------------------------------------------------------------- posts (F277)
def validate_post(doc) -> None:
	if cint(doc.day_headcount) < 0 or cint(doc.night_headcount) < 0:
		frappe.throw(_("The number of guards cannot be negative"))
	if doc.contract:
		customer = frappe.db.get_value("Rental Contract", doc.contract, "customer")
		if doc.customer and customer and doc.customer != customer:
			frappe.throw(_("The contract belongs to another customer"))
		doc.customer = doc.customer or customer


def required(post: dict | object, shift_type: str) -> int:
	return cint(post.get("night_headcount" if shift_type == "Night" else "day_headcount"))


def shift_types(post) -> list[str]:
	return list(PATTERNS[cint(post.get("shift_hours") or 12)])


# ---------------------------------------------------------------- roster (F278)
def shift_window(post: str, day, shift_type: str):
	hours = cint(frappe.db.get_value("Rental Post", post, "shift_hours") or 12)
	pattern = PATTERNS.get(hours)
	if shift_type not in pattern:
		frappe.throw(_("A {0} hour post has no {1} shift").format(hours, _(shift_type)))
	start = get_datetime(f"{getdate(day)} 00:00:00")
	start = add_to_date(start, hours=pattern[shift_type])
	return start, add_to_date(start, hours=hours), hours


def validate_shift(doc) -> None:
	doc.starts_at, doc.ends_at, _hours = shift_window(doc.post, doc.shift_date, doc.shift_type)
	if not doc.guard or doc.status in ("Cancelled", "Absent"):
		return
	bad = problems(doc.guard, doc.shift_date)
	if bad:
		frappe.throw(_("{0} cannot be rostered: {1}").format(doc.guard, "; ".join(bad)))
	clash = frappe.db.sql(
		"""select name from `tabRental Shift` where guard=%s and name!=%s and status in ('Planned','Checked in','Done')
		and starts_at < %s and ends_at > %s limit 1""",
		(
			doc.guard,
			doc.name or "",
			add_to_date(doc.ends_at, hours=MIN_REST_HOURS),
			add_to_date(doc.starts_at, hours=-MIN_REST_HOURS),
		),
	)
	if clash:
		frappe.throw(
			_("{0} is on shift {1} at that time or has less than {2} hours of rest").format(
				doc.guard, clash[0][0], MIN_REST_HOURS
			)
		)
	_check_weekly_rest(doc)


def _worked_days(guard: str, around, exclude: str | None) -> set:
	rows = frappe.db.sql(
		"""select distinct shift_date from `tabRental Shift` where guard=%s and name!=%s
		and status in ('Planned','Checked in','Done') and shift_date between %s and %s""",
		(guard, exclude or "", add_days(around, -6), add_days(around, 6)),
	)
	return {getdate(r[0]) for r in rows}


def _check_weekly_rest(doc) -> None:
	day = getdate(doc.shift_date)
	days = _worked_days(doc.guard, day, doc.name) | {day}
	for back in range(7):
		start = add_days(day, -back)
		if sum(1 for d in days if 0 <= date_diff(d, start) <= 6) > MAX_DAYS_IN_WEEK:
			frappe.throw(
				_("{0} would have no rest day in the week of {1}").format(doc.guard, start),
			)


def weekly_hours(guard: str, day) -> float:
	"""Hours rostered in the seven days ending on ``day``."""
	rows = frappe.db.sql(
		"""select coalesce(sum(timestampdiff(minute, starts_at, ends_at)), 0) from `tabRental Shift`
		where guard=%s and status in ('Planned','Checked in','Done') and shift_date between %s and %s""",
		(guard, add_days(day, -6), day),
	)
	return round(rows[0][0] / 60, 1)


def overtime(day) -> list[dict]:
	"""Guards above the weekly hour limit in the week ending on ``day``."""
	out = []
	names = frappe.get_all(
		"Rental Shift", filters={"shift_date": ["between", [add_days(day, -6), day]]}, pluck="guard"
	)
	for g in sorted({n for n in names if n}):
		hours = weekly_hours(g, day)
		if hours > OVERTIME_WEEKLY_HOURS:
			out.append({"guard": g, "hours": hours, "extra": round(hours - OVERTIME_WEEKLY_HOURS, 1)})
	return out


def add_shift(post: str, day, shift_type: str, guard: str | None = None, **extra) -> str:
	doc = frappe.get_doc(
		{
			"doctype": "Rental Shift",
			"post": post,
			"shift_date": getdate(day),
			"shift_type": shift_type,
			"guard": guard,
			**extra,
		}
	)
	doc.insert()
	return doc.name


def generate(post: str, start, days: int, guards: list[str] | None = None, rotate: bool = True) -> dict:
	"""Fill the roster of ``post`` for ``days`` days from ``start``. Safe to run twice: only missing slots are added.

	Guards are taken from ``guards`` (default every active guard). With ``rotate`` the guard with the fewest
	shifts in the run goes first, which rotates people through days and nights; without it the same names
	come first each day (a fixed team). A slot nobody can fill is created empty and counted as unfilled.
	"""
	doc = frappe.get_doc("Rental Post", post)
	if doc.status != "Active":
		frappe.throw(_("The post is closed"))
	days = cint(days)
	if days < 1 or days > 62:
		frappe.throw(_("Choose between 1 and 62 days"))
	pool = guards or frappe.get_all(
		"Rental Guard", filters={"status": "Active"}, pluck="name", order_by="guard_name"
	)
	load = dict.fromkeys(pool, 0)
	created, unfilled = 0, 0
	for i in range(days):
		day = add_days(getdate(start), i)
		for stype in shift_types(doc):
			have = frappe.db.count(
				"Rental Shift",
				{"post": post, "shift_date": day, "shift_type": stype, "status": ["!=", "Cancelled"]},
			)
			for _slot in range(max(required(doc, stype) - have, 0)):
				order = sorted(pool, key=lambda g: load[g]) if rotate else list(pool)
				placed = False
				for g in order:
					try:
						add_shift(post, day, stype, g)
					except frappe.ValidationError:
						continue
					load[g] += 1
					placed = True
					break
				if not placed:
					add_shift(post, day, stype)
					unfilled += 1
				created += 1
	return {"created": created, "unfilled": unfilled}


def replace(shift: str, new_guard: str, note: str | None = None) -> str:
	"""Cover an absence: the original shift is marked Absent and the replacement gets a shift of their own."""
	old = frappe.get_doc("Rental Shift", shift)
	if old.status in ("Done", "Cancelled"):
		frappe.throw(_("This shift is already {0}").format(_(old.status)))
	if new_guard == old.guard:
		frappe.throw(_("Choose a different guard"))
	if not old.guard:  # an empty slot: just fill it
		old.guard, old.cover_note = new_guard, note
		old.save()
		return old.name
	new = add_shift(
		old.post, old.shift_date, old.shift_type, new_guard, replaces=old.guard, cover_note=note
	)  # validates the licence, overlap and rest rules first
	if old.status == "Planned":
		old.status = "Absent"
		old.save()
	return new


def cancel_shift(shift: str) -> None:
	doc = frappe.get_doc("Rental Shift", shift)
	if doc.status in ("Checked in", "Done"):
		frappe.throw(_("A shift that was worked cannot be cancelled"))
	doc.status = "Cancelled"
	doc.save()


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
	from frappe_rental.services import time_entry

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


# ---------------------------------------------------------------- incidents (F282)
def validate_incident(doc) -> None:
	post = frappe.db.get_value("Rental Post", doc.post, ["customer"], as_dict=True)
	doc.customer = post.customer if post else None
	if doc.shift and frappe.db.get_value("Rental Shift", doc.shift, "post") != doc.post:
		frappe.throw(_("The shift belongs to another post"))
	if doc.client_notified and not doc.notified_on:
		doc.notified_on = now_datetime()


def report_incident(
	post: str,
	description: str,
	severity: str = "Low",
	occurred_at=None,
	guard: str | None = None,
	shift: str | None = None,
	photo: str | None = None,
) -> str:
	doc = frappe.get_doc(
		{
			"doctype": "Rental Incident",
			"post": post,
			"description": description,
			"severity": severity,
			"occurred_at": get_datetime(occurred_at) if occurred_at else now_datetime(),
			"guard": guard,
			"shift": shift,
			"photo": photo,
		}
	)
	doc.insert()
	events.emit("incident_reported", doc)
	return doc.name


def share_with_client(incident: str) -> dict:
	doc = frappe.get_doc("Rental Incident", incident)
	if not doc.customer:
		frappe.throw(_("The post has no customer to share this with"))
	first = not doc.client_notified
	if first:
		doc.client_notified = 1
		doc.save()
	emailed = _email_client(doc) if first else False  # sharing twice does not send twice
	return {"client_notified": 1, "notified_on": doc.notified_on, "emailed": emailed}


def _email_client(doc) -> bool:
	"""Tell the client by email that an incident at their post was shared with them (F326)."""
	from frappe_rental.services import customer_language, rtl

	email = frappe.db.get_value("Customer", doc.customer, "email_id")
	if not email:
		return False
	post = frappe.db.get_value("Rental Post", doc.post, "post_name") or doc.post
	try:
		with customer_language.using(doc.customer) as lang:
			rtl.mail(
				[email],
				_("Incident at {0}").format(post),
				"<p>"
				+ frappe.utils.escape_html(
					_("An incident at {0} on {1} was shared with you.").format(post, doc.occurred_at)
				)
				+ "</p><p>"
				+ frappe.utils.escape_html(doc.description or "")
				+ "</p>",
				lang,
				now=False,
			)
		return True
	except frappe.OutgoingEmailError:  # no outgoing account yet: the incident is still shared in the portal
		return False


def close_incident(incident: str) -> None:
	doc = frappe.get_doc("Rental Incident", incident)
	if doc.status != "Closed":
		doc.status = "Closed"
		doc.save()


INCIDENT_FIELDS = [
	"name",
	"post",
	"guard",
	"shift",
	"occurred_at",
	"severity",
	"status",
	"description",
	"photo",
	"client_notified",
	"notified_on",
]


def incidents(status: str | None = None, post: str | None = None) -> list[dict]:
	filters = {}
	if status:
		filters["status"] = status
	if post:
		filters["post"] = post
	return frappe.get_all(
		"Rental Incident", filters=filters, fields=INCIDENT_FIELDS, order_by="occurred_at desc", limit=200
	)


def client_incidents(customer: str, contract: str | None = None) -> list[dict]:
	"""What a customer may see: incidents at their posts that staff shared with them."""
	filters = {"customer": customer, "client_notified": 1}
	rows = frappe.get_all(
		"Rental Incident",
		filters=filters,
		fields=["post", "occurred_at", "severity", "status", "description", "photo"],
		order_by="occurred_at desc",
		limit=100,
	)
	if contract:
		posts = set(frappe.get_all("Rental Post", filters={"contract": contract}, pluck="name"))
		rows = [r for r in rows if r.post in posts]
	for r in rows:
		r["post_name"] = frappe.db.get_value("Rental Post", r.post, "post_name")
	return rows


# ---------------------------------------------------------------- equipment (F283)
def validate_guard_equipment(doc) -> None:
	if doc.returned_on and getdate(doc.returned_on) < getdate(doc.issued_on):
		frappe.throw(_("It cannot come back before it was issued"))
	if doc.returned_on and not doc.condition_back:
		doc.condition_back = "Good"
	if cint(doc.quantity) < 1:
		frappe.throw(_("Quantity must be at least 1"))


def issue_equipment(
	guard: str, item: str, quantity: int = 1, serial_no: str | None = None, issued_on=None
) -> str:
	if frappe.db.get_value("Rental Guard", guard, "status") != "Active":
		frappe.throw(_("Only an active guard can be issued equipment"))
	if serial_no and frappe.db.exists(
		"Rental Guard Equipment",
		{"item_name": item, "serial_no": serial_no, "returned_on": ["is", "not set"]},
	):
		frappe.throw(_("{0} {1} is already issued").format(item, serial_no))
	doc = frappe.get_doc(
		{
			"doctype": "Rental Guard Equipment",
			"guard": guard,
			"item_name": item,
			"quantity": quantity,
			"serial_no": serial_no,
			"issued_on": getdate(issued_on or nowdate()),
		}
	)
	doc.insert()
	return doc.name


def return_equipment(name: str, condition: str = "Good", returned_on=None) -> str:
	doc = frappe.get_doc("Rental Guard Equipment", name)
	if doc.returned_on:
		return doc.name  # safe to repeat
	doc.returned_on = getdate(returned_on or nowdate())
	doc.condition_back = condition
	doc.save()
	return doc.name


def outstanding_equipment(guard: str) -> list[dict]:
	return frappe.get_all(
		"Rental Guard Equipment",
		filters={"guard": guard, "returned_on": ["is", "not set"]},
		fields=["name", "item_name", "quantity", "serial_no", "issued_on"],
		order_by="issued_on",
	)
