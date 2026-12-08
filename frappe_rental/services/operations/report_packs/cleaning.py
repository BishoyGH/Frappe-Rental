"""Cleaning reports and cards."""

import frappe
from frappe.utils import add_days, flt, nowdate

from frappe_rental.services.cleaning import cleaning
from frappe_rental.services.operations.report_packs.registry import _col, _pct, kpi, report


# ---------------------------------------------------------------- cleaning
@report(
	"cleaning.visits",
	"cleaning",
	"Visits done against planned",
	_col(
		("site", "Site", "Data"),
		("planned", "Planned or done", "Int"),
		("done", "Done", "Int"),
		("missed", "Missed", "Int"),
		("percent", "Done %", "Percent"),
	),
	"Rental Cleaning Visit",
)
def _c_visits(types, start, end) -> list[dict]:
	rows = frappe.db.sql(
		"""select s.site_name as site, count(*) as planned, sum(v.status = 'Done') as done,
			sum(v.status = 'Missed') as missed
		from `tabRental Cleaning Visit` v join `tabRental Cleaning Site` s on s.name = v.site
		where v.visit_date between %s and %s and v.status != 'Cancelled'
		group by v.site, s.site_name order by s.site_name""",
		(start, end),
		as_dict=True,
	)
	for r in rows:
		r["percent"] = _pct(flt(r.done), flt(r.planned))
	return rows


@report(
	"cleaning.quality",
	"cleaning",
	"Quality score by site",
	_col(
		("site", "Site", "Data"),
		("scored", "Visits scored", "Int"),
		("score", "Average score", "Float"),
		("complaints", "Complaints", "Int"),
	),
	"Rental Cleaning Visit",
)
def _c_quality(types, start, end) -> list[dict]:
	return frappe.db.sql(
		"""select s.site_name as site, sum(v.score > 0) as scored, round(avg(nullif(v.score, 0)), 2) as score,
			sum(v.complaint) as complaints
		from `tabRental Cleaning Visit` v join `tabRental Cleaning Site` s on s.name = v.site
		where v.visit_date between %s and %s and v.status = 'Done'
		group by v.site, s.site_name order by score asc""",
		(start, end),
		as_dict=True,
	)


@report(
	"cleaning.supplies",
	"cleaning",
	"Supplies cost by site",
	_col(
		("site", "Site", "Data"),
		("visits", "Visits done", "Int"),
		("hours", "Hours worked", "Float"),
		("cost", "Supplies cost", "Currency"),
	),
	"Rental Cleaning Visit",
)
def _c_supplies(types, start, end) -> list[dict]:
	return frappe.db.sql(
		"""select s.site_name as site, count(*) as visits, coalesce(sum(v.hours), 0) as hours,
			coalesce(sum(v.supplies_cost), 0) as cost
		from `tabRental Cleaning Visit` v join `tabRental Cleaning Site` s on s.name = v.site
		where v.visit_date between %s and %s and v.status = 'Done'
		group by v.site, s.site_name order by cost desc""",
		(start, end),
		as_dict=True,
	)


@report(
	"cleaning.margin",
	"cleaning",
	"Margin per site (before wages)",
	_col(
		("site", "Site", "Data"),
		("billed", "Billed", "Currency"),
		("cost", "Supplies cost", "Currency"),
		("margin", "Margin", "Currency"),
	),
	"Rental Cleaning Billing",
)
def _c_margin(types, start, end) -> list[dict]:
	out = []
	for s in frappe.get_all("Rental Cleaning Site", fields=["name", "site_name"], order_by="site_name"):
		m = cleaning.margin(s.name, start, end)
		if m["billed"] or m["supplies_cost"]:
			out.append(
				{
					"site": s.site_name,
					"billed": m["billed"],
					"cost": m["supplies_cost"],
					"margin": m["margin"],
				}
			)
	return out


@kpi("cleaning.today", "cleaning", "Visits today", "Rental Cleaning Visit")
def _c_today(types) -> int:
	return frappe.db.count("Rental Cleaning Visit", {"visit_date": nowdate(), "status": ["!=", "Cancelled"]})


@kpi("cleaning.missed", "cleaning", "Missed visits, last 30 days", "Rental Cleaning Visit")
def _c_missed(types) -> int:
	return frappe.db.count(
		"Rental Cleaning Visit",
		{"status": "Missed", "visit_date": ["between", [add_days(nowdate(), -29), nowdate()]]},
	)


@kpi("cleaning.low_scores", "cleaning", "Low scores, last 30 days", "Rental Cleaning Visit")
def _c_low(types) -> int:
	return frappe.db.count(
		"Rental Cleaning Visit",
		{"complaint": 1, "visit_date": ["between", [add_days(nowdate(), -29), nowdate()]]},
	)


@kpi("cleaning.sites", "cleaning", "Active sites", "Rental Cleaning Site")
def _c_sites(types) -> int:
	return frappe.db.count("Rental Cleaning Site", {"status": "Active"})
