"""Management analytics (F127 to F135): small read-only queries over bookings, damage, deposits and tax.

Every function returns plain rows (list of dicts) so the report builder, the API and tests share them.
"""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, now_datetime

NOT_REVENUE = ("Draft", "Hold", "Cancelled", "No Show")


def source_performance(from_date, to_date) -> list[dict]:
	"""F127: bookings and confirmed value per booking source in a period (by start date)."""
	rows = frappe.db.sql(
		"""select coalesce(nullif(source, ''), 'Desk') as source,
			count(*) as bookings,
			sum(case when status not in %(skip)s then 1 else 0 end) as confirmed,
			sum(case when status not in %(skip)s then grand_total else 0 end) as value
		from `tabRental Booking`
		where docstatus < 2 and date(from_datetime) between %(f)s and %(t)s
		group by coalesce(nullif(source, ''), 'Desk') order by value desc""",
		{"skip": NOT_REVENUE, "f": getdate(from_date), "t": getdate(to_date)},
		as_dict=True,
	)
	for r in rows:
		r["value"] = flt(r["value"], 2)
		r["avg_value"] = flt(r["value"] / r["confirmed"], 2) if r["confirmed"] else 0.0
	return rows


def cancellations(from_date, to_date) -> list[dict]:
	"""F128: cancelled and no-show bookings per month, with the rate against all bookings that month."""
	rows = frappe.db.sql(
		"""select date_format(from_datetime, '%%Y-%%m') as month, count(*) as bookings,
			sum(case when status = 'Cancelled' then 1 else 0 end) as cancelled,
			sum(case when status = 'No Show' then 1 else 0 end) as no_show
		from `tabRental Booking`
		where date(from_datetime) between %(f)s and %(t)s and (docstatus < 2 or status = 'Cancelled')
		group by date_format(from_datetime, '%%Y-%%m') order by month""",
		{"f": getdate(from_date), "t": getdate(to_date)},
		as_dict=True,
	)
	for r in rows:
		r["cancel_rate"] = flt((r["cancelled"] or 0) * 100 / r["bookings"], 1)
		r["no_show_rate"] = flt((r["no_show"] or 0) * 100 / r["bookings"], 1)
	return rows


def damage_cost(from_date, to_date, group_by="rental_unit") -> list[dict]:
	"""F129: damage reports and their cost (approved amount, else the estimate) per unit or customer."""
	if group_by not in ("rental_unit", "customer"):
		frappe.throw("group_by must be rental_unit or customer")
	rows = frappe.db.sql(
		f"""select coalesce({group_by}, '') as `group`, count(*) as reports,
			sum(case when approved_amount > 0 then approved_amount else estimate_amount end) as cost
		from `tabRental Damage Report`
		where docstatus < 2 and reported_on between %(f)s and %(t)s and status != 'Written Off'
		group by {group_by} order by cost desc""",
		{"f": getdate(from_date), "t": getdate(to_date)},
		as_dict=True,
	)
	for r in rows:
		r["cost"] = flt(r["cost"], 2)
	return rows


BUCKETS = (("0-30", 0, 30), ("31-60", 31, 60), ("61-90", 61, 90), ("90+", 91, 10**6))


def deposit_aging(today=None) -> list[dict]:
	"""F134: money still held as deposits, in age buckets by days since the deposit was created."""
	today = getdate(today or now_datetime())
	rows = frappe.get_all(
		"Rental Deposit",
		filters={"docstatus": ["<", 2], "balance_held": [">", 0]},
		fields=["name", "creation", "balance_held", "currency"],
	)
	out = {label: {"bucket": label, "deposits": 0, "held": 0.0} for label, _a, _b in BUCKETS}
	for r in rows:
		age = (today - getdate(r.creation)).days
		for label, low, high in BUCKETS:
			if low <= age <= high:
				out[label]["deposits"] += 1
				out[label]["held"] = flt(out[label]["held"] + flt(r.balance_held), 2)
				break
	return list(out.values())


def tax_summary(from_date, to_date, company=None) -> list[dict]:
	"""F135: tax collected on submitted rental invoices, per tax account (credit notes subtract)."""
	conditions = "si.docstatus = 1 and si.rental_booking is not null and si.rental_booking != ''"
	conditions += " and si.posting_date between %(f)s and %(t)s"
	values = {"f": getdate(from_date), "t": getdate(to_date)}
	if company:
		conditions += " and si.company = %(company)s"
		values["company"] = company
	rows = frappe.db.sql(
		f"""select t.account_head as account, t.rate as rate,
			sum(t.base_tax_amount) as tax, sum(si.base_net_total) as taxable
		from `tabSales Taxes and Charges` t join `tabSales Invoice` si on si.name = t.parent
		where {conditions} group by t.account_head, t.rate order by tax desc""",
		values,
		as_dict=True,
	)
	for r in rows:
		r["tax"] = flt(r["tax"], 2)
		r["taxable"] = flt(r["taxable"], 2)
	return rows


def stay_kpis(from_date, to_date, rental_type=None, company=None) -> dict:
	"""F125: occupancy, ADR (revenue per occupied unit-day) and RevPAR (revenue per available unit-day)."""
	from frappe.utils import date_diff

	from frappe_rental.services.operations import reports

	days = date_diff(to_date, from_date) + 1
	if days <= 0:
		frappe.throw("The period must end after it starts")
	units = reports.occupancy(
		f"{getdate(from_date)} 00:00:00", f"{add_days(to_date, 1)} 00:00:00", rental_type=rental_type
	)
	available = len(units) * days
	occupied = flt(sum(flt(u["booked_hours"]) for u in units) / 24, 2)
	revenue = flt(sum(flt(r.revenue) for r in reports.revenue(from_date, to_date, company)), 2)
	return {
		"unit_days_available": available,
		"unit_days_occupied": occupied,
		"occupancy_pct": flt(occupied * 100 / available, 1) if available else 0.0,
		"revenue": revenue,
		"adr": flt(revenue / occupied, 2) if occupied else 0.0,
		"revpar": flt(revenue / available, 2) if available else 0.0,
	}


def year_over_year(from_date, to_date, company=None) -> dict:
	"""F140: revenue for a period against the same period one year earlier."""
	from frappe.utils import add_years

	from frappe_rental.services.operations import reports

	def total(a, b):
		return flt(sum(flt(r.revenue) for r in reports.revenue(a, b, company)), 2)

	current = total(from_date, to_date)
	previous = total(add_years(from_date, -1), add_years(to_date, -1))
	change = flt((current - previous) * 100 / previous, 1) if previous else None
	return {"current": current, "previous": previous, "change_pct": change}


def staff_performance(from_date, to_date) -> list[dict]:
	"""F137: confirmed bookings created and handovers posted per staff user in a period."""
	args = {"f": getdate(from_date), "t": getdate(to_date)}
	bookings = frappe.db.sql(
		"""select owner as user, count(*) as n from `tabRental Booking`
		where docstatus = 1 and date(creation) between %(f)s and %(t)s group by owner""",
		args,
		as_dict=True,
	)
	handovers = frappe.db.sql(
		"""select owner as user, count(*) as n from `tabRental Handover`
		where docstatus = 1 and date(posted_on) between %(f)s and %(t)s group by owner""",
		args,
		as_dict=True,
	)
	rows: dict[str, dict] = {}
	for key, source in (("bookings", bookings), ("handovers", handovers)):
		for r in source:
			row = rows.setdefault(r["user"], {"user": r["user"], "bookings": 0, "handovers": 0})
			row[key] = r["n"]
	return sorted(rows.values(), key=lambda r: -(r["bookings"] + r["handovers"]))


def _live_bookings(start, end) -> list:
	"""Confirmed bookings overlapping [start, end] with their lines (unit, qty, own window if any)."""
	rows = frappe.db.sql(
		"""select b.name, b.customer, b.grand_total, l.rental_unit, l.qty,
			coalesce(l.from_datetime, b.from_datetime) as f, coalesce(l.to_datetime, b.to_datetime) as t
		from `tabRental Booking Line` l join `tabRental Booking` b on b.name = l.parent
		where b.docstatus = 1 and b.status in ('Confirmed', 'Checked Out', 'Returned', 'Closed')
			and coalesce(l.from_datetime, b.from_datetime) < %(end)s
			and coalesce(l.to_datetime, b.to_datetime) > %(start)s""",
		{"start": start, "end": end},
		as_dict=True,
	)
	return rows


def forecast(from_date=None, days: int = 90) -> list[dict]:
	"""F124: per day, booked unit quantity and revenue spread evenly over each booking's days."""
	from datetime import datetime, time, timedelta

	days = max(1, min(int(days), 366))
	start = getdate(from_date or now_datetime())
	end = start + timedelta(days=days)
	by_day = {
		start + timedelta(days=i): {"date": start + timedelta(days=i), "units": 0.0, "revenue": 0.0}
		for i in range(days)
	}
	rows = _live_bookings(datetime.combine(start, time.min), datetime.combine(end, time.min))
	totals: dict[str, int] = {}
	for r in rows:
		totals[r.name] = totals.get(r.name, 0) + 1
	for r in rows:
		first, last = getdate(r.f), getdate(r.t - timedelta(seconds=1)) if r.t > r.f else getdate(r.f)
		span = max((last - first).days + 1, 1)
		share = flt(r.grand_total) / span / totals[r.name]
		day = max(first, start)
		while day <= min(last, end - timedelta(days=1)):
			by_day[day]["units"] += flt(r.qty) or 1
			by_day[day]["revenue"] += share
			day += timedelta(days=1)
	out = list(by_day.values())
	for row in out:
		row["revenue"] = flt(row["revenue"], 2)
	return out


def repeat_customers(from_date, to_date) -> dict:
	"""F126: customers booking in the period, split into new (first ever booking in the period) and repeat."""
	rows = frappe.db.sql(
		"""select customer, count(*) as bookings, sum(grand_total) as value, min(from_datetime) as first_in_period
		from `tabRental Booking`
		where docstatus = 1 and status not in %(skip)s and date(from_datetime) between %(f)s and %(t)s
		group by customer""",
		{"skip": NOT_REVENUE, "f": getdate(from_date), "t": getdate(to_date)},
		as_dict=True,
	)
	earlier = set(
		frappe.db.sql_list(
			"""select distinct customer from `tabRental Booking`
			where docstatus = 1 and status not in %(skip)s and date(from_datetime) < %(f)s""",
			{"skip": NOT_REVENUE, "f": getdate(from_date)},
		)
	)
	repeat = [r for r in rows if r.customer in earlier or r.bookings > 1]
	return {
		"customers": len(rows),
		"new": len(rows) - len(repeat),
		"repeat": len(repeat),
		"repeat_rate": flt(len(repeat) * 100 / len(rows), 1) if rows else 0.0,
		"top": sorted(
			({"customer": r.customer, "bookings": r.bookings, "value": flt(r.value, 2)} for r in rows),
			key=lambda r: -r["value"],
		)[:10],
	}


def utilisation_heatmap(from_date, to_date, rental_type=None) -> list[dict]:
	"""F130: booked hours per unit and weekday (0 = Monday) inside the period."""
	from datetime import datetime, time, timedelta

	start = datetime.combine(getdate(from_date), time.min)
	end = datetime.combine(getdate(to_date) + timedelta(days=1), time.min)
	allowed = None
	if rental_type:
		allowed = set(frappe.get_all("Rental Unit", filters={"rental_type": rental_type}, pluck="name"))
	cells: dict[tuple[str, int], float] = {}
	for r in _live_bookings(start, end):
		if not r.rental_unit or (allowed is not None and r.rental_unit not in allowed):
			continue
		cursor, stop = max(r.f, start), min(r.t, end)
		while cursor < stop:
			midnight = datetime.combine(cursor.date() + timedelta(days=1), time.min)
			piece = min(midnight, stop)
			key = (r.rental_unit, cursor.weekday())
			cells[key] = cells.get(key, 0.0) + (piece - cursor).total_seconds() / 3600
			cursor = piece
	return [
		{"rental_unit": unit, "weekday": day, "hours": flt(hours, 1)}
		for (unit, day), hours in sorted(cells.items())
	]


def booking_funnel(from_date, to_date) -> list[dict]:
	"""F136: holds, confirmations and cancellations from the event log. Search and quote steps are not recorded."""
	counts = dict(
		frappe.db.sql(
			"""select event, count(*) from `tabRental Event Log`
			where event in ('booking_held', 'booking_confirmed', 'booking_cancelled')
				and date(creation) between %(f)s and %(t)s group by event""",
			{"f": getdate(from_date), "t": getdate(to_date)},
		)
	)
	held = counts.get("booking_held", 0)
	confirmed = counts.get("booking_confirmed", 0)
	return [
		{"step": "held", "count": held, "pct_of_held": 100.0 if held else 0.0},
		{
			"step": "confirmed",
			"count": confirmed,
			"pct_of_held": flt(confirmed * 100 / held, 1) if held else 0.0,
		},
		{
			"step": "cancelled",
			"count": counts.get("booking_cancelled", 0),
			"pct_of_held": flt(counts.get("booking_cancelled", 0) * 100 / held, 1) if held else 0.0,
		},
	]


def price_vs_demand(from_date, to_date, rental_type=None) -> list[dict]:
	"""F131: per day, units booked, occupancy % and the average nightly price paid, to show how price follows demand.

	Counts live bookings (Confirmed, Checked Out, Returned, Closed) by the days each line covers. The daily
	price of a line is its amount spread over the days it covers.
	"""
	from datetime import timedelta

	from frappe.utils import get_datetime

	first, last = getdate(from_date), getdate(to_date)
	if last < first:
		frappe.throw(_("The period must end after it starts"))
	unit_filters = {"status": ["!=", "Retired"], "is_group": 0}
	if rental_type:
		unit_filters["rental_type"] = rental_type
	units = frappe.db.count("Rental Unit", unit_filters)
	type_sql = "and b.rental_type = %(rtype)s" if rental_type else ""
	rows = frappe.db.sql(
		f"""select l.qty, l.amount, coalesce(l.from_datetime, b.from_datetime) as f,
			coalesce(l.to_datetime, b.to_datetime) as t
		from `tabRental Booking Line` l join `tabRental Booking` b on b.name = l.parent
		where b.docstatus = 1 and b.status in %(live)s {type_sql}
		and date(coalesce(l.from_datetime, b.from_datetime)) <= %(last)s
		and date(coalesce(l.to_datetime, b.to_datetime)) >= %(first)s""",
		{
			"live": ("Confirmed", "Checked Out", "Returned", "Closed"),
			"rtype": rental_type,
			"first": first,
			"last": last,
		},
		as_dict=True,
	)
	days = {}
	day = first
	while day <= last:
		days[day] = {"booked": 0.0, "revenue": 0.0}
		day += timedelta(days=1)
	for r in rows:
		start, end = getdate(get_datetime(r.f)), getdate(get_datetime(r.t))
		span = max((end - start).days, 1)
		qty = flt(r.qty) or 1.0
		for i in range(span):
			d = start + timedelta(days=i)
			if d in days:
				days[d]["booked"] += qty
				days[d]["revenue"] += flt(r.amount) / span
	return [
		{
			"date": str(d),
			"units": units,
			"booked": flt(v["booked"], 2),
			"occupancy_pct": flt(v["booked"] * 100 / units, 1) if units else 0.0,
			"avg_price": flt(v["revenue"] / v["booked"], 2) if v["booked"] else 0.0,
		}
		for d, v in days.items()
	]


def margin(from_date, to_date, company=None) -> list[dict]:
	"""F133: per unit, invoiced revenue minus cleaning, maintenance and damage cost in the period.

	Revenue is the base net amount of submitted invoice lines for the unit (posting date in the period). Cleaning
	and maintenance cost come from finished housekeeping tasks (``cost`` field, by completion date); the task type
	Maintenance counts as maintenance, every other type as cleaning. Damage is the approved amount, else the estimate.
	"""
	first, last = getdate(from_date), getdate(to_date)
	if last < first:
		frappe.throw(_("The period must end after it starts"))
	rows: dict[str, dict] = {}

	def row(unit):
		return rows.setdefault(
			unit, {"rental_unit": unit, "revenue": 0.0, "cleaning": 0.0, "maintenance": 0.0, "damage": 0.0}
		)

	company_sql = "and si.company = %(company)s" if company else ""
	for r in frappe.db.sql(
		f"""select i.rental_unit as unit, sum(i.base_net_amount) as amount
		from `tabSales Invoice Item` i join `tabSales Invoice` si on si.name = i.parent
		where si.docstatus = 1 and i.rental_unit is not null and i.rental_unit != ''
		and si.posting_date between %(f)s and %(t)s {company_sql} group by i.rental_unit""",
		{"f": first, "t": last, "company": company},
		as_dict=True,
	):
		row(r.unit)["revenue"] = flt(r.amount, 2)
	for r in frappe.db.sql(
		"""select rental_unit as unit, task_type, sum(cost + ifnull(parts_cost, 0)) as cost from `tabRental Housekeeping Task`
		where status = 'Done' and cost > 0 and date(completed_on) between %(f)s and %(t)s
		group by rental_unit, task_type""",
		{"f": first, "t": last},
		as_dict=True,
	):
		row(r.unit)["maintenance" if r.task_type == "Maintenance" else "cleaning"] += flt(r.cost, 2)
	for r in frappe.db.sql(
		"""select rental_unit as unit,
			sum(case when approved_amount > 0 then approved_amount else estimate_amount end) as cost
		from `tabRental Damage Report`
		where docstatus < 2 and status != 'Written Off' and rental_unit is not null and rental_unit != ''
		and reported_on between %(f)s and %(t)s group by rental_unit""",
		{"f": first, "t": last},
		as_dict=True,
	):
		row(r.unit)["damage"] = flt(r.cost, 2)
	out = []
	for r in rows.values():
		r["cost"] = flt(r["cleaning"] + r["maintenance"] + r["damage"], 2)
		r["margin"] = flt(r["revenue"] - r["cost"], 2)
		r["margin_pct"] = flt(r["margin"] / r["revenue"] * 100, 1) if r["revenue"] else None
		out.append(r)
	return sorted(out, key=lambda r: r["margin"])


def total_cost_of_ownership(unit: str, company=None) -> dict:
	"""F230: purchase cost plus every cleaning, maintenance and damage cost, against lifetime revenue."""
	if not frappe.db.exists("Rental Unit", unit):
		frappe.throw(_("Unknown unit {0}").format(unit))
	row = next(
		(r for r in margin("2000-01-01", "2099-12-31", company) if r["rental_unit"] == unit),
		{"revenue": 0.0, "cleaning": 0.0, "maintenance": 0.0, "damage": 0.0},
	)
	purchase = flt(frappe.db.get_value("Rental Unit", unit, "purchase_cost"), 2)
	running = flt(row["cleaning"] + row["maintenance"] + row["damage"], 2)
	total = flt(purchase + running, 2)
	revenue = flt(row["revenue"], 2)
	return {
		"rental_unit": unit,
		"purchase_cost": purchase,
		"cleaning": row["cleaning"],
		"maintenance": row["maintenance"],
		"damage": row["damage"],
		"total_cost": total,
		"revenue": revenue,
		"net": flt(revenue - total, 2),
		"paid_back": bool(purchase) and revenue >= total,
	}
