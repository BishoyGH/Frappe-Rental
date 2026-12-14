"""Rental reports and dashboard figures (T30). Read-only queries; every report module calls these.

- revenue: invoiced net revenue (base currency) by rental type and location, from submitted Sales
  Invoices linked to orders, credit notes included. It reconciles to the GL: the same invoices'
  income-account entries add up to the same total (tested).
- occupancy / utilisation: booked hours of each unit in a period over the hours in the period,
  from orders that hold a unit (Hold, Confirmed, Active).
- overdue returns: active orders past their end.
- unit history: orders and blocks of one unit, newest first.
- asset ROI: revenue per unit against the linked asset's purchase amount.
- availability: free units in a window, through the T15 search service.
"""

import frappe
from frappe.utils import add_days, flt, get_datetime, now_datetime

LIVE = ("Hold", "Confirmed", "Active")


def revenue(from_date, to_date, company=None, group_by="rental_type") -> list[dict]:
	if group_by not in ("rental_type", "location"):
		frappe.throw("group_by must be rental_type or location")
	conditions, values = _invoice_conditions(from_date, to_date, company)
	return frappe.db.sql(
		f"""select coalesce(b.{group_by}, '') as `group`, sum(i.base_net_amount) as revenue,
			count(distinct si.name) as invoices
		from `tabSales Invoice Item` i
		join `tabSales Invoice` si on si.name = i.parent
		join `tabRental Order` b on b.name = si.rental_order
		where {conditions}
		group by b.{group_by} order by revenue desc""",
		values,
		as_dict=True,
	)


def revenue_gl_total(from_date, to_date, company=None) -> float:
	"""The same invoices' income entries in the GL (credit minus debit), for reconciliation."""
	conditions, values = _invoice_conditions(from_date, to_date, company)
	row = frappe.db.sql(
		f"""select sum(g.credit - g.debit) from `tabGL Entry` g
		join `tabAccount` a on a.name = g.account and a.root_type = 'Income'
		where g.is_cancelled = 0 and g.voucher_type = 'Sales Invoice' and g.voucher_no in (
			select si.name from `tabSales Invoice` si
			join `tabRental Order` b on b.name = si.rental_order
			where {conditions})""",
		values,
	)
	return flt(row[0][0]) if row else 0.0


def _invoice_conditions(from_date, to_date, company):
	conditions = "si.docstatus = 1 and si.posting_date between %(from_date)s and %(to_date)s"
	values = {"from_date": from_date, "to_date": to_date}
	if company:
		conditions += " and si.company = %(company)s"
		values["company"] = company
	return conditions, values


def occupancy(from_datetime, to_datetime, location=None, rental_type=None) -> list[dict]:
	start, end = get_datetime(from_datetime), get_datetime(to_datetime)
	period_hours = (end - start).total_seconds() / 3600
	if period_hours <= 0:
		frappe.throw("The period must end after it starts")
	filters = {"status": ["!=", "Retired"], "is_group": 0}
	if location:
		filters["location"] = location
	if rental_type:
		filters["rental_type"] = rental_type
	units = frappe.get_all(
		"Rental Unit", filters=filters, fields=["name", "rental_item", "rental_type", "location"]
	)
	booked = {u.name: 0.0 for u in units}
	if units:
		rows = frappe.db.sql(
			"""select l.rental_unit, coalesce(l.from_datetime, b.start_datetime) as f,
				coalesce(l.to_datetime, b.end_datetime, %(end)s) as t
			from `tabRental Order Line` l join `tabRental Order` b on b.name = l.parent
			where b.status in %(live)s and l.rental_unit in %(units)s
			and coalesce(l.from_datetime, b.start_datetime) < %(end)s
			and coalesce(l.to_datetime, b.end_datetime, %(end)s) > %(start)s""",
			{"live": LIVE, "units": tuple(booked), "start": start, "end": end},
			as_dict=True,
		)
		for r in rows:
			overlap = (min(get_datetime(r.t), end) - max(get_datetime(r.f), start)).total_seconds() / 3600
			booked[r.rental_unit] = min(booked[r.rental_unit] + max(overlap, 0), period_hours)
	return [
		{
			**u,
			"booked_hours": flt(booked[u.name], 2),
			"period_hours": flt(period_hours, 2),
			"occupancy_pct": flt(booked[u.name] / period_hours * 100, 2),
		}
		for u in units
	]


def overdue_returns(now=None) -> list[dict]:
	now = get_datetime(now or now_datetime())
	rows = frappe.get_all(
		"Rental Order",
		filters={"status": "Active", "end_datetime": ["<", now]},
		fields=["name", "customer", "rental_type", "location", "end_datetime"],
		order_by="end_datetime asc",
	)
	for r in rows:
		r["hours_overdue"] = flt((now - get_datetime(r.end_datetime)).total_seconds() / 3600, 1)
	return rows


def unit_history(unit: str) -> list[dict]:
	events = []
	for r in frappe.db.sql(
		"""select b.name, b.customer, b.status, coalesce(l.from_datetime, b.start_datetime) as at
		from `tabRental Order Line` l join `tabRental Order` b on b.name = l.parent
		where l.rental_unit = %s and b.status != 'Cancelled'""",
		unit,
		as_dict=True,
	):
		events.append(
			{"at": r.at, "kind": "Order", "reference": r.name, "detail": f"{r.customer} ({r.status})"}
		)
	for r in frappe.get_all(
		"Rental Block", filters={"rental_unit": unit}, fields=["name", "from_datetime", "reason"]
	):
		events.append({"at": r.from_datetime, "kind": "Block", "reference": r.name, "detail": r.reason})
	return sorted(events, key=lambda e: get_datetime(e["at"]), reverse=True)


def asset_roi(company=None) -> list[dict]:
	filters = {"asset": ["is", "set"]}
	units = frappe.get_all("Rental Unit", filters=filters, fields=["name", "asset"])
	out = []
	for u in units:
		cost = flt(frappe.db.get_value("Asset", u.asset, "gross_purchase_amount"))
		conditions = "si.docstatus = 1 and i.rental_unit = %(unit)s"
		values = {"unit": u.name}
		if company:
			conditions += " and si.company = %(company)s"
			values["company"] = company
		revenue = frappe.db.sql(
			f"""select sum(i.base_net_amount) from `tabSales Invoice Item` i
			join `tabSales Invoice` si on si.name = i.parent where {conditions}""",
			values,
		)[0][0]
		revenue = flt(revenue)
		out.append(
			{
				"rental_unit": u.name,
				"asset": u.asset,
				"cost": cost,
				"revenue": revenue,
				"roi_pct": flt((revenue - cost) / cost * 100, 2) if cost else None,
			}
		)
	return out


def kpis(company=None, now=None) -> dict:
	"""Dashboard cards: units by status, live orders, overdue returns, revenue this month, deposits held."""
	now = get_datetime(now or now_datetime())
	month_start = now.replace(day=1).date()
	units = frappe.db.sql("select status, count(*) as n from `tabRental Unit` group by status", as_dict=True)
	deposits = frappe.db.sql("select sum(balance_held) from `tabRental Deposit`")[0][0]
	return {
		"units": {r.status: r.n for r in units},
		"active_orders": frappe.db.count("Rental Order", {"status": ["in", ("Confirmed", "Active")]}),
		"active": frappe.db.count("Rental Order", {"status": "Active"}),
		"overdue_returns": len(overdue_returns(now)),
		"revenue_this_month": flt(sum(flt(r.revenue) for r in revenue(month_start, now.date(), company))),
		"deposits_held": flt(deposits),
	}


def today_board(now=None, location=None, limit=50) -> dict:
	"""Starts, ends and running orders for the dashboard (F089), plus requests still waiting for a unit.

	Day boundaries are taken from ``now`` as given (callers pass site-local time).
	"""
	from frappe_rental.services.orders import lines

	now = get_datetime(now or now_datetime())
	start = now.replace(hour=0, minute=0, second=0, microsecond=0)
	end = add_days(start, 1)
	base = {}
	if location:
		base["location"] = location
	fields = ["name", "customer", "rental_type", "location", "status", "start_datetime", "end_datetime"]

	def fetch(extra, order):
		return frappe.get_all(
			"Rental Order", filters={**base, **extra}, fields=fields, order_by=order, limit=limit
		)

	return {
		"starting": fetch(
			{"status": ["in", ("Confirmed", "Hold")], "start_datetime": ["between", (start, end)]},
			"start_datetime asc",
		),
		"ending": fetch(
			{"status": ["in", ("Confirmed", "Active")], "end_datetime": ["between", (start, end)]},
			"end_datetime asc",
		),
		"running": fetch({"status": "Active", "end_datetime": [">=", end]}, "end_datetime asc"),
		"overdue": overdue_returns(now)[:limit],
		"unfilled": lines.unfilled()[:limit],
	}
