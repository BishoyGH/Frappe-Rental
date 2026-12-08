"""Security guarding reports and cards (F284)."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from frappe_rental.services.guarding import guarding
from frappe_rental.services.operations.report_packs.registry import _col, _pct, kpi, report


# ---------------------------------------------------------------- security guarding (F284)
def _guard_posts() -> list[dict]:
	return frappe.get_all(
		"Rental Post",
		filters={"status": "Active"},
		fields=["name", "post_name", "customer", "day_headcount", "night_headcount"],
		order_by="post_name",
	)


@report(
	"guarding.coverage",
	"guarding",
	"Coverage against required",
	_col(
		("post", "Post", "Data"),
		("required", "Places required", "Int"),
		("filled", "Places filled", "Int"),
		("shortfall", "Unfilled", "Int"),
		("percent", "Covered %", "Percent"),
	),
	"Rental Shift",
)
def _g_coverage(types, start, end) -> list[dict]:
	if (end - start).days > 92:
		frappe.throw(_("Coverage is shown for at most 92 days"))
	out = []
	for p in _guard_posts():
		need = filled = 0
		day = start
		while day <= end:
			for c in guarding.coverage(p.name, day):
				need += c["required"]
				filled += c["filled"]
			day = add_days(day, 1)
		out.append(
			{
				"post": p.post_name,
				"required": need,
				"filled": filled,
				"shortfall": max(need - filled, 0),
				"percent": _pct(filled, need),
			}
		)
	return sorted(out, key=lambda r: r["percent"])


@report(
	"guarding.absences",
	"guarding",
	"Absences and replacements",
	_col(
		("guard", "Guard", "Data"),
		("absent", "Days absent", "Int"),
		("covered", "Covered by a replacement", "Int"),
		("late", "Late arrivals", "Int"),
	),
	"Rental Shift",
)
def _g_absences(types, start, end) -> list[dict]:
	return frappe.db.sql(
		"""select coalesce(g.guard_name, s.guard) as guard, sum(s.status = 'Absent') as absent,
			sum(s.status = 'Absent' and exists (select 1 from `tabRental Shift` r where r.replaces = s.name
				and r.status != 'Cancelled')) as covered,
			sum(s.late_minutes > 0) as late
		from `tabRental Shift` s left join `tabRental Guard` g on g.name = s.guard
		where s.shift_date between %s and %s and s.guard is not null
		group by s.guard, g.guard_name having absent > 0 or late > 0 order by absent desc, late desc""",
		(start, end),
		as_dict=True,
	)


@report(
	"guarding.overtime",
	"guarding",
	"Overtime over the weekly limit",
	_col(
		("guard", "Guard", "Data"),
		("week_ending", "Week ending", "Date"),
		("hours", "Hours", "Float"),
		("extra", "Overtime hours", "Float"),
	),
	"Rental Shift",
)
def _g_overtime(types, start, end) -> list[dict]:
	out = []
	day = end
	names = {g.name: g.guard_name for g in frappe.get_all("Rental Guard", fields=["name", "guard_name"])}
	while day >= start and len(out) < 300:
		for r in guarding.overtime(day):
			out.append(
				{
					"guard": names.get(r["guard"], r["guard"]),
					"week_ending": day,
					"hours": r["hours"],
					"extra": r["extra"],
				}
			)
		day = add_days(day, -7)
	return out


@report(
	"guarding.licences",
	"guarding",
	"Licences, training and medical expiring",
	_col(
		("guard", "Guard", "Data"),
		("what", "What", "Data"),
		("expires_on", "Expires on", "Date"),
		("state", "State", "Data"),
	),
	"Rental Guard",
)
def _g_licences(types, start, end) -> list[dict]:
	return [
		{
			"guard": r["guard_name"],
			"what": r["what"],
			"expires_on": r["expires_on"],
			"state": _("Expired") if r["expired"] else _("Expiring"),
		}
		for r in guarding.expiring()
	]


@report(
	"guarding.billing",
	"guarding",
	"Billed against shifts worked",
	_col(
		("post", "Post", "Data"),
		("worked", "Shifts worked", "Int"),
		("billed", "Shifts billed", "Int"),
		("net", "Billed amount", "Currency"),
		("credit", "Shortfall credit", "Currency"),
	),
	"Rental Post Billing",
)
def _g_billing(types, start, end) -> list[dict]:
	billed = {
		r.post: r
		for r in frappe.db.sql(
			"""select post, sum(shifts_billed) as shifts, sum(net_amount) as net, sum(shortfall_credit) as credit
			from `tabRental Post Billing` where period_end >= %s and period_start <= %s group by post""",
			(start, end),
			as_dict=True,
		)
	}
	worked = {
		r.post: r.n
		for r in frappe.db.sql(
			"""select post, count(*) as n from `tabRental Shift` where shift_date between %s and %s
			and status in ('Checked in', 'Done') group by post""",
			(start, end),
			as_dict=True,
		)
	}
	out = []
	for p in frappe.get_all("Rental Post", fields=["name", "post_name"], order_by="post_name"):
		b = billed.get(p.name)
		if b or worked.get(p.name):
			out.append(
				{
					"post": p.post_name,
					"worked": cint(worked.get(p.name)),
					"billed": cint(b.shifts) if b else 0,
					"net": flt(b.net, 2) if b else 0,
					"credit": flt(b.credit, 2) if b else 0,
				}
			)
	return out


@report(
	"guarding.incidents",
	"guarding",
	"Incidents by post",
	_col(
		("post", "Post", "Data"),
		("incidents", "Incidents", "Int"),
		("serious", "High or critical", "Int"),
		("open", "Still open", "Int"),
	),
	"Rental Incident",
)
def _g_incidents(types, start, end) -> list[dict]:
	return frappe.db.sql(
		"""select coalesce(p.post_name, i.post) as post, count(*) as incidents,
			sum(i.severity in ('High', 'Critical')) as serious, sum(i.status = 'Open') as open
		from `tabRental Incident` i left join `tabRental Post` p on p.name = i.post
		where date(i.occurred_at) between %s and %s group by i.post, p.post_name order by incidents desc""",
		(start, end),
		as_dict=True,
	)


@kpi("guarding.filled_today", "guarding", "Places filled today", "Rental Shift", "text")
def _g_filled_today(types) -> str:
	today = getdate(nowdate())
	need = filled = 0
	for p in _guard_posts():
		for c in guarding.coverage(p.name, today):
			need += c["required"]
			filled += c["filled"]
	return f"{filled} / {need}"


@kpi("guarding.licences", "guarding", "Licences expiring (30 days)", "Rental Guard")
def _g_licence_count(types) -> int:
	return len(guarding.expiring())


@kpi("guarding.open_incidents", "guarding", "Open incidents", "Rental Incident")
def _g_open_incidents(types) -> int:
	return frappe.db.count("Rental Incident", {"status": "Open"})


@kpi("guarding.absent_today", "guarding", "Absent today", "Rental Shift")
def _g_absent_today(types) -> int:
	return frappe.db.count("Rental Shift", {"shift_date": nowdate(), "status": "Absent"})
