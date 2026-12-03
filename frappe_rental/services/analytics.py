"""Management analytics (F127 to F135): small read-only queries over bookings, damage, deposits and tax.

Every function returns plain rows (list of dicts) so the report builder, the API and tests share them.
"""

import frappe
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

	from frappe_rental.services import reports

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

	from frappe_rental.services import reports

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
