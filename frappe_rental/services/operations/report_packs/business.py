"""Business reports every pack shares, and the extra reports of the five business groups."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from frappe_rental.services.operations import reports
from frappe_rental.services.operations.report_packs.registry import GROUPS, LIVE, _col, _in, kpi, report

BUSINESS = {
	"revenue": ("Revenue by type", "Rental Booking"),
	"receivables": ("Receivables by customer", "Rental Booking"),
	"overdue": ("Overdue returns", "Rental Booking"),
	"customers": ("Top customers", "Rental Booking"),
	"utilisation": ("Utilisation by unit", "Rental Unit"),
}


def _revenue(types, start, end) -> list[dict]:
	rows = reports.revenue(start, end)
	return [
		{"type": r.group, "revenue": flt(r.revenue, 2), "invoices": r.invoices}
		for r in rows
		if types is None or r.group in types
	]


def _receivables(types, start, end) -> list[dict]:
	cond, values = _in(types)
	return frappe.db.sql(
		f"""select si.customer as customer, count(*) as invoices, sum(si.outstanding_amount) as outstanding,
			min(si.due_date) as oldest_due
		from `tabSales Invoice` si join `tabRental Booking` b on b.name = si.rental_booking
		where si.docstatus = 1 and si.outstanding_amount > 0 and {cond}
		group by si.customer order by outstanding desc limit 200""",
		values,
		as_dict=True,
	)


def _overdue(types, start, end) -> list[dict]:
	rows = reports.overdue_returns()
	return [
		{
			"booking": r.name,
			"customer": r.customer,
			"type": r["rental_type"],
			"due": r.to_datetime,
			"hours": r.hours_overdue,
		}
		for r in rows
		if types is None or r.rental_type in types
	]


def _customers(types, start, end) -> list[dict]:
	cond, values = _in(types)
	return frappe.db.sql(
		f"""select b.customer as customer, count(*) as bookings, sum(b.grand_total) as total
		from `tabRental Booking` b
		where b.docstatus = 1 and b.status in %(live)s and date(b.from_datetime) between %(f)s and %(t)s
		and {cond} group by b.customer order by total desc limit 20""",
		{**values, "live": LIVE, "f": start, "t": end},
		as_dict=True,
	)


def _utilisation(types, start, end) -> list[dict]:
	rows = []
	for typ in types or [None]:
		rows += reports.occupancy(f"{start} 00:00:00", f"{end} 23:59:59", rental_type=typ)
	rows = sorted(rows, key=lambda r: -r["occupancy_pct"])
	return [
		{
			"unit": r["name"],
			"type": r["rental_type"],
			"booked_hours": r["booked_hours"],
			"percent": r["occupancy_pct"],
		}
		for r in rows[:300]
	]


def _register_business(pack: str) -> None:
	cols = {
		"revenue": _col(
			("type", "Rental type", "Data"),
			("revenue", "Revenue", "Currency"),
			("invoices", "Invoices", "Int"),
		),
		"receivables": _col(
			("customer", "Customer", "Data"),
			("invoices", "Invoices", "Int"),
			("outstanding", "Outstanding", "Currency"),
			("oldest_due", "Oldest due date", "Date"),
		),
		"overdue": _col(
			("booking", "Booking", "Data"),
			("customer", "Customer", "Data"),
			("type", "Rental type", "Data"),
			("due", "Was due", "Datetime"),
			("hours", "Hours overdue", "Float"),
		),
		"customers": _col(
			("customer", "Customer", "Data"), ("bookings", "Bookings", "Int"), ("total", "Total", "Currency")
		),
		"utilisation": _col(
			("unit", "Unit", "Data"),
			("type", "Rental type", "Data"),
			("booked_hours", "Booked hours", "Float"),
			("percent", "Utilisation %", "Percent"),
		),
	}
	fns = {
		"revenue": _revenue,
		"receivables": _receivables,
		"overdue": _overdue,
		"customers": _customers,
		"utilisation": _utilisation,
	}
	for name, (label, doctype) in BUSINESS.items():
		if name == "utilisation" and pack == "core":
			continue
		report(f"{pack}.{name}", pack, label, cols[name], doctype)(fns[name])

	def active(types):
		cond, values = _in(types)
		return frappe.db.sql(
			f"select count(*) from `tabRental Booking` b where b.docstatus=1 and b.status in ('Confirmed','Checked Out') and {cond}",
			values,
		)[0][0]

	def revenue_month(types):
		today = getdate(nowdate())
		return flt(sum(r["revenue"] for r in _revenue(types, today.replace(day=1), today)), 2)

	def overdue_count(types):
		return len(_overdue(types, None, None))

	def utilisation_30(types):
		today = getdate(nowdate())
		rows = _utilisation(types, add_days(today, -29), today)
		return flt(sum(r["percent"] for r in rows) / len(rows), 1) if rows else 0.0

	def receivable_total(types):
		return flt(sum(flt(r["outstanding"]) for r in _receivables(types, None, None)), 2)

	kpi(f"{pack}.active", pack, "Active bookings")(active)
	kpi(f"{pack}.revenue_month", pack, "Revenue this month", kind="money")(revenue_month)
	kpi(f"{pack}.overdue", pack, "Overdue returns")(overdue_count)
	if pack == "core":
		kpi("core.receivables", pack, "Outstanding invoices", kind="money")(receivable_total)
	else:
		kpi(f"{pack}.utilisation", pack, "Utilisation, last 30 days", kind="percent")(utilisation_30)


for _pack in ("core", *GROUPS):
	_register_business(_pack)


# ---------------------------------------------------------------- extra reports for the groups
@report(
	"vehicles.expiries",
	"vehicles",
	"Registration and insurance expiring",
	_col(
		("unit", "Unit", "Data"),
		("what", "What", "Data"),
		("expires_on", "Expires on", "Date"),
		("days", "Days left", "Int"),
	),
	"Rental Unit",
)
def _vehicle_expiries(types, start, end) -> list[dict]:
	return _unit_expiries(
		types, (("registration_expiry", _("Registration")), ("insurance_expiry", _("Insurance")))
	)


@report(
	"equipment.expiries",
	"equipment",
	"Warranty and service contract ending",
	_col(
		("unit", "Unit", "Data"),
		("what", "What", "Data"),
		("expires_on", "Expires on", "Date"),
		("days", "Days left", "Int"),
	),
	"Rental Unit",
)
def _equipment_expiries(types, start, end) -> list[dict]:
	return _unit_expiries(
		types, (("warranty_expiry", _("Warranty")), ("service_contract_expiry", _("Service contract")))
	)


def _unit_expiries(types, fields) -> list[dict]:
	today = getdate(nowdate())
	limit = add_days(today, 60)
	rows = []
	for u in frappe.get_all(
		"Rental Unit",
		filters={"rental_type": ["in", types or [""]], "status": ["!=", "Retired"]},
		fields=["name", *[f for f, _l in fields]],
	):
		for field, label in fields:
			if u[field] and getdate(u[field]) <= limit:
				rows.append(
					{
						"unit": u.name,
						"what": label,
						"expires_on": u[field],
						"days": (getdate(u[field]) - today).days,
					}
				)
	return sorted(rows, key=lambda r: r["days"])


@report(
	"vehicles.damage",
	"vehicles",
	"Damage cost by unit",
	_col(("rental_unit", "Unit", "Data"), ("reports", "Damage reports", "Int"), ("cost", "Cost", "Currency")),
	"Rental Damage Report",
)
@report(
	"equipment.damage",
	"equipment",
	"Damage cost by unit",
	_col(("rental_unit", "Unit", "Data"), ("reports", "Damage reports", "Int"), ("cost", "Cost", "Currency")),
	"Rental Damage Report",
)
def _damage(types, start, end) -> list[dict]:
	from frappe_rental.services.operations import analytics

	units = set(frappe.get_all("Rental Unit", filters={"rental_type": ["in", types or [""]]}, pluck="name"))
	rows = analytics.damage_cost(start, end, "rental_unit")
	out = []
	for r in rows:
		unit = r.get("group") or r.get("rental_unit")
		if unit in units:
			out.append(
				{
					"rental_unit": unit,
					"reports": cint(r.get("reports") or r.get("count") or 0),
					"cost": flt(r.get("cost") or r.get("total") or 0, 2),
				}
			)
	return out


@report(
	"halls.upcoming",
	"halls",
	"Coming bookings (next 30 days)",
	_col(
		("booking", "Booking", "Data"),
		("customer", "Customer", "Data"),
		("starts", "Starts", "Datetime"),
		("guests", "Guests", "Int"),
		("total", "Total", "Currency"),
	),
)
@report(
	"housing.upcoming",
	"housing",
	"Coming arrivals (next 30 days)",
	_col(
		("booking", "Booking", "Data"),
		("customer", "Customer", "Data"),
		("starts", "Starts", "Datetime"),
		("guests", "Guests", "Int"),
		("total", "Total", "Currency"),
	),
)
@report(
	"services.upcoming",
	"services",
	"Coming bookings (next 30 days)",
	_col(
		("booking", "Booking", "Data"),
		("customer", "Customer", "Data"),
		("starts", "Starts", "Datetime"),
		("guests", "Guests", "Int"),
		("total", "Total", "Currency"),
	),
)
@report(
	"equipment.upcoming",
	"equipment",
	"Coming bookings (next 30 days)",
	_col(
		("booking", "Booking", "Data"),
		("customer", "Customer", "Data"),
		("starts", "Starts", "Datetime"),
		("guests", "Guests", "Int"),
		("total", "Total", "Currency"),
	),
)
@report(
	"vehicles.upcoming",
	"vehicles",
	"Coming bookings (next 30 days)",
	_col(
		("booking", "Booking", "Data"),
		("customer", "Customer", "Data"),
		("starts", "Starts", "Datetime"),
		("guests", "Guests", "Int"),
		("total", "Total", "Currency"),
	),
)
def _upcoming(types, start, end) -> list[dict]:
	today = getdate(nowdate())
	return frappe.get_all(
		"Rental Booking",
		filters={
			"docstatus": 1,
			"status": ["in", ("Confirmed", "Hold")],
			"rental_type": ["in", types or [""]],
			"from_datetime": ["between", [f"{today} 00:00:00", f"{add_days(today, 30)} 23:59:59"]],
		},
		fields=[
			"name as booking",
			"customer",
			"from_datetime as starts",
			"guests",
			"grand_total as total",
		],
		order_by="from_datetime asc",
		limit=200,
	)


@kpi("halls.coming", "halls", "Bookings in the next 7 days")
@kpi("housing.coming", "housing", "Arrivals in the next 7 days")
@kpi("services.coming", "services", "Bookings in the next 7 days")
@kpi("equipment.coming", "equipment", "Bookings in the next 7 days")
@kpi("vehicles.coming", "vehicles", "Bookings in the next 7 days")
def _coming(types) -> int:
	today = getdate(nowdate())
	return frappe.db.count(
		"Rental Booking",
		{
			"docstatus": 1,
			"status": ["in", ("Confirmed", "Hold")],
			"rental_type": ["in", types or [""]],
			"from_datetime": ["between", [f"{today} 00:00:00", f"{add_days(today, 7)} 23:59:59"]],
		},
	)
