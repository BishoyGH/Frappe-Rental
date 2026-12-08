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
	get_datetime,
	getdate,
	nowdate,
)

from frappe_rental.services.operations import events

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


# Split modules: their public names stay reachable here for existing callers.
from frappe_rental.services.guarding.attendance import (  # noqa: E402, F401
	board,
	check_in,
	check_out,
	coverage,
	from_epoch_ms,
	log_hours,
	mark_absent,
)
from frappe_rental.services.guarding.incidents import (  # noqa: E402, F401
	INCIDENT_FIELDS,
	_email_client,
	client_incidents,
	close_incident,
	incidents,
	issue_equipment,
	outstanding_equipment,
	report_incident,
	return_equipment,
	share_with_client,
	validate_guard_equipment,
	validate_incident,
)
