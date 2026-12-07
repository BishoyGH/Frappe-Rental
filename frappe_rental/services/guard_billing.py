"""Guard billing (F280) and minimum coverage with shortfall credit (F281).

A post is billed for a finished period (default one calendar month) as one Billable Event on its contract.
Rules in short:
- Only worked shifts (status Done) are billed. The rate comes from the post: ``rate`` for day and evening
  shifts, ``night_rate`` for night shifts, or ``rate`` plus ``night_premium_percent`` when no night rate is set.
- ``billing_basis`` Per shift: one rate per shift. Per hour: the rate is per hour and hours are the time between
  check-in and check-out (the planned shift length when a time is missing).
- Shifts that start on a day of the post's holiday list add ``holiday_premium_percent``.
- Overtime: in one calendar week (Monday to Sunday) a guard's hours at this post above ``OVERTIME_WEEKLY_HOURS``
  add ``overtime_premium_percent`` of the hourly equivalent of the rate on the extra hours.
- Minimum coverage: the post's day and night headcount is the promise. Each day of the period, every required
  place that no worked shift filled is a shortfall; it takes ``shortfall_credit_percent`` of the rate of that shift
  off the bill. Only days before today count, and only from the day the post was created.
- A period is billed once (``Rental Post Billing``, one row per post and start date). If the credit is larger than
  the charge nothing is queued and the row shows the net as zero. Safe to run twice.
"""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, get_first_day, get_last_day, getdate, nowdate

from frappe_rental.services import billable_events, guarding, isolate

OVERTIME_WEEKLY_HOURS = guarding.OVERTIME_WEEKLY_HOURS
WORKED = ("Done",)


def validate_billing(doc) -> None:
	if getdate(doc.period_end) < getdate(doc.period_start):
		frappe.throw(_("The period must end on or after its start"))
	doc.customer = doc.customer or frappe.db.get_value("Rental Post", doc.post, "customer")
	doc.contract = doc.contract or frappe.db.get_value("Rental Post", doc.post, "contract")


def _unit_rate(post, shift_type: str) -> float:
	"""Rate of one shift (Per shift) or one hour (Per hour), with the night premium when it applies."""
	rate = flt(post.rate)
	if shift_type == "Night":
		if flt(post.night_rate):
			return flt(post.night_rate)
		return rate * (1 + flt(post.night_premium_percent) / 100)
	return rate


def _holidays(post, start, end) -> set:
	if not post.holiday_list:
		return set()
	return {
		getdate(d)
		for d in frappe.get_all(
			"Holiday",
			filters={"parent": post.holiday_list, "holiday_date": ["between", [start, end]]},
			pluck="holiday_date",
		)
	}


def _hours(shift) -> float:
	if shift.check_in and shift.check_out:
		secs = (
			frappe.utils.get_datetime(shift.check_out) - frappe.utils.get_datetime(shift.check_in)
		).total_seconds()
		return max(secs, 0) / 3600
	return (
		frappe.utils.get_datetime(shift.ends_at) - frappe.utils.get_datetime(shift.starts_at)
	).total_seconds() / 3600


def compute(post: str, start, end, today=None) -> dict:
	"""Work out the bill of a post for ``start`` to ``end``. Writes nothing."""
	doc = frappe.get_doc("Rental Post", post)
	start, end = getdate(start), getdate(end)
	today = getdate(today or nowdate())
	per_hour = doc.billing_basis == "Per hour"
	hours_in_shift = frappe.utils.cint(doc.shift_hours or 12)
	holidays = _holidays(doc, start, end)
	shifts = frappe.get_all(
		"Rental Shift",
		filters={
			"post": post,
			"shift_date": ["between", [start, end]],
			"status": ["in", list(WORKED)],
			"guard": ["is", "set"],
		},
		fields=["name", "guard", "shift_date", "shift_type", "starts_at", "ends_at", "check_in", "check_out"],
		order_by="shift_date, starts_at",
	)
	base = premium = 0.0
	week_hours: dict = {}
	lines = []
	for s in shifts:
		hours = _hours(s)
		plain = flt(doc.rate)
		unit = _unit_rate(doc, s.shift_type)
		amount = unit * (hours if per_hour else 1)
		flat = plain * (hours if per_hour else 1)
		base += flat
		extra = amount - flat  # night premium or night rate
		if getdate(s.shift_date) in holidays:
			extra += amount * flt(doc.holiday_premium_percent) / 100
		premium += extra
		day = getdate(s.shift_date)
		week = add_days(day, -day.weekday())
		week_hours[(s.guard, week)] = week_hours.get((s.guard, week), 0) + hours
	overtime = 0.0
	for (guard, week), hours in sorted(week_hours.items(), key=lambda x: str(x[0][1])):
		extra_hours = hours - OVERTIME_WEEKLY_HOURS
		if extra_hours > 0 and flt(doc.overtime_premium_percent):
			hourly = flt(doc.rate) if per_hour else flt(doc.rate) / hours_in_shift
			amount = extra_hours * hourly * flt(doc.overtime_premium_percent) / 100
			overtime += amount
			lines.append(_("Overtime {0}, week of {1}: {2} hours").format(guard, week, round(extra_hours, 1)))
	short_n, credit = shortfall(doc, start, end, today)
	if short_n:
		lines.append(_("Unfilled shifts: {0}").format(short_n))
	return {
		"post": post,
		"shifts": len(shifts),
		"base": flt(base, 2),
		"premium": flt(premium, 2),
		"overtime": flt(overtime, 2),
		"shortfall_shifts": short_n,
		"credit": flt(credit, 2),
		"net": flt(base + premium + overtime - credit, 2),
		"lines": lines,
	}


def shortfall(doc, start, end, today=None) -> tuple[int, float]:
	"""Required places nobody filled on the days from ``start`` to ``end`` (before today), and their credit."""
	today = getdate(today or nowdate())
	pct = flt(doc.shortfall_credit_percent)
	first = max(getdate(start), getdate(doc.creation))
	last = min(getdate(end), add_days(today, -1))
	if pct <= 0 or last < first:
		return 0, 0.0
	per_hour = doc.billing_basis == "Per hour"
	hours = frappe.utils.cint(doc.shift_hours or 12)
	filled: dict = {}
	for r in frappe.db.sql(
		"""select shift_date, shift_type, count(*) from `tabRental Shift`
		where post=%s and shift_date between %s and %s and status in ('Planned','Checked in','Done') and guard is not null and guard != ''
		group by shift_date, shift_type""",
		(doc.name, first, last),
	):
		filled[(getdate(r[0]), r[1])] = r[2]
	missing, credit = 0, 0.0
	day = first
	while day <= last:
		for stype in guarding.shift_types(doc):
			need = guarding.required(doc, stype)
			gap = max(need - filled.get((day, stype), 0), 0)
			if gap:
				missing += gap
				credit += gap * _unit_rate(doc, stype) * (hours if per_hour else 1) * pct / 100
		day = add_days(day, 1)
	return missing, credit


def _description(post, r: dict, start, end) -> str:
	text = _("Guarding {0}, {1} to {2}: {3} shifts {4}").format(
		post.post_name, start, end, r["shifts"], flt(r["base"], 2)
	)
	if r["premium"]:
		text += _(", night and holiday premium {0}").format(r["premium"])
	if r["overtime"]:
		text += _(", overtime {0}").format(r["overtime"])
	if r["credit"]:
		text += _(", shortfall credit -{0} for {1} unfilled shifts").format(
			r["credit"], r["shortfall_shifts"]
		)
	return text


def bill(post: str, start, end, today=None) -> dict:
	"""Bill a finished period once. Returns the Rental Post Billing row and its event (if any)."""
	today = getdate(today or nowdate())
	start, end = getdate(start), getdate(end)
	if end >= today:
		frappe.throw(_("Only a finished period can be billed"))
	existing = frappe.db.get_value("Rental Post Billing", {"post": post, "period_start": start}, "name")
	if existing:
		return {
			"name": existing,
			"event": frappe.db.get_value("Rental Post Billing", existing, "billable_event"),
			"repeat": True,
		}
	doc = frappe.get_doc("Rental Post", post)
	if not doc.contract:
		frappe.throw(_("Link the post to a contract before billing it"))
	if not flt(doc.rate):
		frappe.throw(_("Set the rate of the post first"))
	r = compute(post, start, end, today)
	event = None
	if r["net"] > 0:
		event = billable_events.add(
			None,
			"Timesheet",
			r["net"],
			_description(doc, r, start, end),
			event_date=end,
			contract=doc.contract,
		)
	row = frappe.get_doc(
		{
			"doctype": "Rental Post Billing",
			"post": post,
			"period_start": start,
			"period_end": end,
			"shifts_billed": r["shifts"],
			"base_amount": r["base"],
			"premium_amount": r["premium"],
			"overtime_amount": r["overtime"],
			"shortfall_shifts": r["shortfall_shifts"],
			"shortfall_credit": r["credit"],
			"net_amount": max(r["net"], 0),
			"billable_event": event,
			"lines": "\n".join(r["lines"]),
		}
	)
	row.insert()
	return {"name": row.name, "event": event, "repeat": False, **r}


def month_bounds(day) -> tuple:
	day = getdate(day)
	return get_first_day(day), get_last_day(day)


def run(today=None) -> int:
	"""Daily: bill the previous calendar month of every active post that has a contract and a rate."""
	today = getdate(today or nowdate())
	start, end = month_bounds(add_months(get_first_day(today), -1))
	done = 0
	for p in frappe.get_all(
		"Rental Post", filters={"status": "Active", "contract": ["is", "set"], "rate": [">", 0]}, pluck="name"
	):
		if frappe.db.exists("Rental Post Billing", {"post": p, "period_start": start}):
			continue
		ok, _r = isolate.call(f"guard billing {p}", bill, p, start, end, today)
		done += 1 if ok else 0
	return done


def periods(post: str, limit: int = 12) -> list[dict]:
	return frappe.get_all(
		"Rental Post Billing",
		filters={"post": post},
		fields=[
			"name",
			"period_start",
			"period_end",
			"shifts_billed",
			"base_amount",
			"premium_amount",
			"overtime_amount",
			"shortfall_shifts",
			"shortfall_credit",
			"net_amount",
			"billable_event",
			"lines",
		],
		order_by="period_start desc",
		limit=limit,
	)
