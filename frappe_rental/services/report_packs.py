"""Report packs (F284, F291 to F294): ready-made reports and dashboard cards for each kind of business.

A *pack* is a named list of reports and KPI cards. Which packs show follows what is installed:

- ``core`` is always on: revenue, receivables, overdue and top customers for the whole business.
- ``guarding``, ``cleaning`` and ``machines`` switch on when one of their industry presets is installed or
  their data exists (posts, cleaning sites, meters).
- ``vehicles``, ``equipment``, ``halls``, ``housing`` and ``services`` switch on when a Rental Type installed from
  a preset of that archetype group exists (tools are part of ``equipment``). They carry the same four business
  reports and four cards, limited to those types, plus one or two reports of their own, so every installed
  preset has at least utilisation, revenue, overdue and customer reports.

Uninstalling the presets (F263) hides the pack again; nothing is deleted. Each report names the DocType the
caller must be allowed to read. A report is a function returning rows, with a fixed column list, so the same
result feeds the screen, the CSV export and the API. Saved filters are kept per user in the user's defaults.
"""

import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from frappe_rental.rental.presets import industries as data
from frappe_rental.services import (
	cleaning,
	guarding,
	industry_presets,
	meter_periods,
	metering,
	reports,
)

FILTERS_KEY = "rental_report_filters"
MAX_DAYS = 366
LIVE = ("Confirmed", "Checked Out", "Returned", "Closed")

GROUPS = {
	"vehicles": {
		"label": "Vehicles and boats",
		"icon": "🚗",
		"archetypes": ("vehicle_day", "vessel_day"),
	},
	"equipment": {
		"label": "Equipment and tools",
		"icon": "🛠️",
		"archetypes": ("gear_day", "gear_hour", "pooled_day", "batch_week"),
	},
	"halls": {
		"label": "Halls, rooms and events",
		"icon": "🏛️",
		"archetypes": ("venue_day", "room_hour", "desk_day"),
	},
	"housing": {
		"label": "Housing, stays and storage",
		"icon": "🏠",
		"archetypes": ("stay_night", "lease_month", "storage_month"),
	},
	"services": {
		"label": "Services and subscriptions",
		"icon": "🧰",
		"archetypes": ("service_hour", "service_day", "service_use", "subscription_month"),
	},
}
SPECIAL = {
	"guarding": {
		"label": "Security guarding",
		"icon": "🛡️",
		"presets": (
			"fixed_post_guarding",
			"mobile_patrol_service",
			"escort_security",
			"event_security_cover",
			"security_guard_and_event_staff",
			"event_security_guards",
		),
		"data": "Rental Post",
	},
	"cleaning": {
		"label": "Cleaning companies",
		"icon": "🧹",
		"presets": ("recurring_site_cleaning", "deep_cleaning_service", "post_construction_cleaning"),
		"data": "Rental Cleaning Site",
	},
	"machines": {
		"label": "Machines and printers",
		"icon": "🖨️",
		"presets": ("printer_and_copier_lease",),
		"data": "Rental Meter",
	},
}
CORE = {"label": "Whole business", "icon": "📊"}

# fieldname, label, type (Data, Int, Float, Currency, Date, Percent)
REPORTS: dict[str, dict] = {}
KPIS: dict[str, dict] = {}


def _col(*specs) -> list[dict]:
	return [{"key": k, "label": label, "type": t} for k, label, t in specs]


def report(key: str, pack: str, label: str, columns: list[dict], doctype: str = "Rental Booking", **extra):
	def wrap(fn):
		REPORTS[key] = {
			"key": key,
			"pack": pack,
			"label": label,
			"columns": columns,
			"doctype": doctype,
			"fn": fn,
			**extra,
		}
		return fn

	return wrap


def kpi(key: str, pack: str, label: str, doctype: str = "Rental Booking", kind: str = "number"):
	def wrap(fn):
		KPIS[key] = {"key": key, "pack": pack, "label": label, "doctype": doctype, "kind": kind, "fn": fn}
		return fn

	return wrap


# ---------------------------------------------------------------- which packs show
def _archetypes() -> dict[str, str]:
	return {industry_presets.key_for(r[0]): r[2] for r in data.INDUSTRIES}


def group_types(group: str) -> list[str]:
	"""Rental Types installed from a preset of the group's archetypes."""
	arch = _archetypes()
	wanted = GROUPS[group]["archetypes"]
	return sorted(
		name for key, name in industry_presets.installed_by_key().items() if arch.get(key) in wanted
	)


def _special_on(pack: str) -> bool:
	spec = SPECIAL[pack]
	installed = industry_presets.installed_by_key()
	if any(k in installed for k in spec["presets"]):
		return True
	return bool(frappe.db.count(spec["data"]))


def turned_off() -> set[str]:
	"""Packs a manager hid in Settings (F323). The core pack cannot be hidden."""
	raw = frappe.db.get_single_value("Rental Settings", "report_packs_off") or ""
	return {p.strip() for p in raw.replace(",", "\n").splitlines() if p.strip()} - {"core"}


def all_packs() -> list[str]:
	return ["core", *SPECIAL, *GROUPS]


def enabled_packs() -> list[str]:
	out = ["core"]
	out += [p for p in SPECIAL if _special_on(p)]
	out += [g for g in GROUPS if group_types(g)]
	off = turned_off()
	return [p for p in out if p not in off]


def pack_info(pack: str) -> dict:
	spec = CORE if pack == "core" else SPECIAL.get(pack) or GROUPS[pack]
	return {"key": pack, "label": _(spec["label"]), "icon": spec["icon"]}


def _scope(pack: str) -> list[str] | None:
	"""Rental Types a generic pack is limited to (None = all of them)."""
	if pack in GROUPS:
		return group_types(pack) or ["\u0000"]
	return None


# ---------------------------------------------------------------- catalogue and run
def catalogue(user: str | None = None) -> list[dict]:
	"""Enabled packs with the reports and cards the user may read."""
	out = []
	for pack in enabled_packs():
		reps = [
			{"key": r["key"], "label": _(r["label"]), "columns": _cols(r), "params": r.get("params", "dates")}
			for r in REPORTS.values()
			if r["pack"] == pack and frappe.has_permission(r["doctype"], "read", user=user)
		]
		cards = [
			{"key": k["key"], "label": _(k["label"]), "kind": k["kind"]}
			for k in KPIS.values()
			if k["pack"] == pack and frappe.has_permission(k["doctype"], "read", user=user)
		]
		if reps or cards:
			out.append({**pack_info(pack), "reports": reps, "cards": cards})
	return out


def _cols(r: dict) -> list[dict]:
	return [{**c, "label": _(c["label"])} for c in r["columns"]]


def _need(key: str, table: dict) -> dict:
	item = table.get(key)
	if not item:
		frappe.throw(_("Unknown report {0}").format(key))
	if item["pack"] not in enabled_packs():
		frappe.throw(_("This report is not switched on for your industries"))
	if not frappe.has_permission(item["doctype"], "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return item


def dates(from_date=None, to_date=None) -> tuple:
	end = getdate(to_date or nowdate())
	start = getdate(from_date) if from_date else add_days(end, -29)
	if start > end:
		frappe.throw(_("The start date must not be after the end date"))
	if (end - start).days > MAX_DAYS:
		frappe.throw(_("Choose a period of at most {0} days").format(MAX_DAYS))
	return start, end


def run(key: str, from_date=None, to_date=None) -> dict:
	r = _need(key, REPORTS)
	start, end = dates(from_date, to_date)
	rows = r["fn"](_scope(r["pack"]), start, end)
	return {
		"key": key,
		"label": _(r["label"]),
		"from_date": start,
		"to_date": end,
		"columns": _cols(r),
		"rows": rows,
	}


def export_csv(key: str, from_date=None, to_date=None) -> str:
	import csv
	import io

	res = run(key, from_date, to_date)
	buf = io.StringIO()
	w = csv.writer(buf)
	w.writerow([c["label"] for c in res["columns"]])
	for row in res["rows"]:
		w.writerow(["" if row.get(c["key"]) is None else row.get(c["key"]) for c in res["columns"]])
	return buf.getvalue()


def cards(pack: str) -> list[dict]:
	"""Values of the pack's dashboard cards (cards the user may not read are left out)."""
	if pack not in enabled_packs():
		frappe.throw(_("This pack is not switched on for your industries"))
	out = []
	for k in KPIS.values():
		if k["pack"] != pack or not frappe.has_permission(k["doctype"], "read"):
			continue
		value = k["fn"](_scope(pack))
		out.append({"key": k["key"], "label": _(k["label"]), "kind": k["kind"], "value": value})
	return out


# ---------------------------------------------------------------- saved filters (per user)
def saved_filters(user: str | None = None) -> dict:
	user = user or frappe.session.user
	try:
		stored = json.loads(frappe.db.get_default(FILTERS_KEY, parent=user) or "{}")
	except ValueError:
		stored = {}
	return stored if isinstance(stored, dict) else {}


def save_filters(key: str, from_date=None, to_date=None, days: int | None = None) -> dict:
	"""Remember a report's period: either the last ``days`` days (moves with today) or fixed dates."""
	_need(key, REPORTS)
	entry: dict = {}
	if days:
		entry["days"] = max(1, min(cint(days), MAX_DAYS))
	else:
		start, end = dates(from_date, to_date)
		entry = {"from_date": str(start), "to_date": str(end)}
	allf = saved_filters()
	allf[key] = entry
	frappe.defaults.set_user_default(FILTERS_KEY, json.dumps(allf), user=frappe.session.user)
	return allf


def clear_filters(key: str) -> dict:
	allf = saved_filters()
	allf.pop(key, None)
	frappe.defaults.set_user_default(FILTERS_KEY, json.dumps(allf), user=frappe.session.user)
	return allf


def resolve_filters(key: str, user: str | None = None) -> dict:
	"""The saved period of a report as dates (``days`` is counted back from today), or an empty dict."""
	entry = saved_filters(user).get(key)
	if not entry:
		return {}
	if entry.get("days"):
		end = getdate(nowdate())
		return {"from_date": add_days(end, 1 - cint(entry["days"])), "to_date": end}
	return {"from_date": getdate(entry["from_date"]), "to_date": getdate(entry["to_date"])}


# ---------------------------------------------------------------- helpers
def _in(types) -> tuple[str, dict]:
	"""SQL condition on ``b.rental_type`` for a pack scope."""
	if types is None:
		return "1=1", {}
	return "b.rental_type in %(types)s", {"types": tuple(types)}


def _pct(part, whole) -> float:
	return flt(part / whole * 100, 1) if whole else 0.0


def _days(start, end) -> int:
	return (end - start).days + 1


# ---------------------------------------------------------------- business reports (every pack)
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
	from frappe_rental.services import analytics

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


# ---------------------------------------------------------------- machines and metered use
@report(
	"machines.allowance",
	"machines",
	"Usage against allowance",
	_col(
		("contract", "Contract", "Data"),
		("used", "Used", "Float"),
		("allowance", "Allowance", "Float"),
		("percent", "Used %", "Percent"),
		("extra", "Extra", "Float"),
	),
	"Rental Contract",
)
def _m_allowance(types, start, end) -> list[dict]:
	return [
		{
			"contract": r["contract"],
			"used": flt(r["used"]),
			"allowance": flt(r["allowance"]),
			"percent": flt(r["percent"], 1),
			"extra": flt(r["extra"]),
		}
		for r in meter_periods.overview()
	]


@report(
	"machines.overage",
	"machines",
	"Over-use to bill",
	_col(
		("contract", "Contract", "Data"),
		("extra", "Extra use", "Float"),
		("amount", "To bill", "Currency"),
		("currency", "Currency", "Data"),
	),
	"Rental Contract",
)
def _m_overage(types, start, end) -> list[dict]:
	return [
		{
			"contract": r["contract"],
			"extra": flt(r["extra"]),
			"amount": flt(r["amount"], 2),
			"currency": r.get("currency"),
		}
		for r in meter_periods.overview()
		if flt(r["extra"]) > 0
	]


@report(
	"machines.readings_due",
	"machines",
	"Readings due",
	_col(
		("contract", "Contract", "Data"),
		("unit", "Unit", "Data"),
		("last", "Last reading", "Date"),
		("days", "Days ago", "Int"),
	),
	"Rental Meter Reading",
)
def _m_due(types, start, end) -> list[dict]:
	return [
		{"contract": r["contract"], "unit": r["unit"], "last": r["last"], "days": r["days"]}
		for r in meter_periods.missed_readings()
	]


@report(
	"machines.hours",
	"machines",
	"Use per machine",
	_col(
		("label", "Meter", "Data"),
		("unit", "Unit", "Data"),
		("meter_unit", "Measured in", "Data"),
		("used", "Used", "Float"),
	),
	"Rental Meter Reading",
)
def _m_hours(types, start, end) -> list[dict]:
	rows = metering.usage_rows(from_date=start, to_date=end)
	return [
		{"label": r["label"], "unit": r["unit"], "meter_unit": r["meter_unit"], "used": flt(r["used"])}
		for r in rows
		if flt(r["used"]) > 0
	]


@report(
	"machines.utilisation",
	"machines",
	"Utilisation of metered machines",
	_col(
		("unit", "Unit", "Data"),
		("type", "Rental type", "Data"),
		("booked_hours", "Booked hours", "Float"),
		("percent", "Utilisation %", "Percent"),
	),
	"Rental Unit",
)
def _m_utilisation(types, start, end) -> list[dict]:
	metered = set(frappe.get_all("Rental Meter", filters={"status": "Active"}, pluck="rental_unit"))
	rows = reports.occupancy(f"{start} 00:00:00", f"{end} 23:59:59")
	return sorted(
		(
			{
				"unit": r["name"],
				"type": r["rental_type"],
				"booked_hours": r["booked_hours"],
				"percent": r["occupancy_pct"],
			}
			for r in rows
			if r["name"] in metered
		),
		key=lambda r: -r["percent"],
	)


@kpi("machines.near_limit", "machines", "Contracts near their limit", "Rental Contract")
def _m_near(types) -> int:
	return sum(1 for r in meter_periods.overview() if r.get("near_limit"))


@kpi("machines.readings_due", "machines", "Readings due", "Rental Meter Reading")
def _m_due_count(types) -> int:
	return len(meter_periods.missed_readings())


@kpi("machines.overage", "machines", "Over-use to bill", "Rental Contract", "money")
def _m_over_total(types) -> float:
	return flt(sum(flt(r["amount"]) for r in meter_periods.overview() if flt(r["extra"]) > 0), 2)


@kpi("machines.metered", "machines", "Active meters", "Rental Meter")
def _m_meters(types) -> int:
	return frappe.db.count("Rental Meter", {"status": "Active"})
