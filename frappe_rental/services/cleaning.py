"""Cleaning companies (F285 to F290): crews, sites, recurring visits, supplies, quality score, billing.

Plain Python, no HTTP. Titles are market terms (no licensing law covers cleaning), kept in the preset per language.

Rules in short:
- A site belongs to a customer (and usually a contract), has an area in square metres, a crew, a visit pattern
  (Daily, Weekly on named weekdays, Monthly on a day) and a checklist that is copied into every visit.
- ``plan`` adds Planned visits for a range and is safe to run twice (one Scheduled visit per site and day). The
  daily ``run`` plans ``PLAN_AHEAD_DAYS`` ahead, and marks Planned visits of earlier days Missed with an alert.
- A visit lists supplies and machine hours with their cost; the cost totals on the visit and feeds the margin.
- The client or staff rate a visit 1 to 5. A score of ``LOW_SCORE`` or less is flagged as a complaint with an alert.
- F325: a supply line may name a stock item. Finishing the visit issues those items from the site's warehouse (or
  the item's default) through one Stock Entry (``visit_parts.issue_stock``) and prices a line from the item's cost
  when none is typed. A low score also opens a Ticket in ERPNext Issue for the customer (kept on the visit), and a
  site with a rental unit gets a Done housekeeping task for each finished visit.
- Billing per finished month, once per site (``Rental Cleaning Billing``), as one Billable Event on the contract:
  Per site is one flat monthly rate; Per square metre is rate times area per month; Per hour is rate times the
  hours of Done visits. Extra visits and deep-clean visits are one-off charges at their own rate.
"""

import calendar

import frappe
from frappe import _
from frappe.utils import add_days, add_months, cint, flt, get_first_day, get_last_day, getdate, nowdate

from frappe_rental.services import billable_events, events, isolate

PLAN_AHEAD_DAYS = 14
MAX_PLAN_DAYS = 92
LOW_SCORE = 2
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
OPEN_VISIT = ("Planned",)


# ---------------------------------------------------------------- validation
def validate_crew(doc) -> None:
	if not doc.members and doc.status == "Active":
		return  # an empty crew is allowed while it is being set up


def validate_site(doc) -> None:
	if flt(doc.area_sqm) < 0:
		frappe.throw(_("The area cannot be negative"))
	if doc.contract:
		customer = frappe.db.get_value("Rental Contract", doc.contract, "customer")
		if doc.customer and customer and doc.customer != customer:
			frappe.throw(_("The contract belongs to another customer"))
		doc.customer = doc.customer or customer
	if doc.frequency == "Weekly":
		bad = [d for d in weekdays(doc) if d not in range(7)]
		if bad or not weekdays(doc):
			frappe.throw(_("Name the weekdays of the visits, for example Mon,Wed"))
	if doc.frequency == "Monthly" and not 1 <= cint(doc.day_of_month) <= 31:
		frappe.throw(_("Choose a day of the month from 1 to 31"))
	if doc.billing_basis == "Per square metre" and not flt(doc.area_sqm):
		frappe.throw(_("Billing per square metre needs the area of the site"))
	if doc.end_date and doc.start_date and getdate(doc.end_date) < getdate(doc.start_date):
		frappe.throw(_("The site cannot end before it starts"))


def validate_visit(doc) -> None:
	site = frappe.db.get_value(
		"Rental Cleaning Site", doc.site, ["customer", "crew", "checklist"], as_dict=True
	)
	doc.customer = site.customer
	doc.crew = doc.crew or site.crew
	if not doc.checklist:
		doc.checklist = site.checklist
	total = 0.0
	for row in doc.uses:
		if flt(row.quantity) < 0:
			frappe.throw(_("Quantity cannot be negative"))
		row.cost = flt(flt(row.quantity) * flt(row.unit_cost), 2)
		total += row.cost
	doc.supplies_cost = flt(total, 2)
	if doc.score is not None and cint(doc.score) and not 1 <= cint(doc.score) <= 5:
		frappe.throw(_("The score is from 1 to 5"))
	if cint(doc.score) and doc.status != "Done":
		frappe.throw(_("Only a finished visit can be scored"))
	if cint(doc.score) and cint(doc.score) <= LOW_SCORE:
		doc.complaint = 1


def validate_billing(doc) -> None:
	if getdate(doc.period_end) < getdate(doc.period_start):
		frappe.throw(_("The period must end on or after its start"))


# ---------------------------------------------------------------- schedule (F287)
def weekdays(site) -> list[int]:
	names = [n.strip().title()[:3] for n in (site.get("weekdays") or "").split(",") if n.strip()]
	return [DAYS.index(n) if n in DAYS else -1 for n in names]


def due_on(site, day) -> bool:
	day = getdate(day)
	if site.start_date and day < getdate(site.start_date):
		return False
	if site.end_date and day > getdate(site.end_date):
		return False
	if site.frequency == "Daily":
		return True
	if site.frequency == "Weekly":
		return day.weekday() in weekdays(site)
	last = calendar.monthrange(day.year, day.month)[1]
	return day.day == min(cint(site.day_of_month), last)


def plan(site: str, start, days: int) -> dict:
	"""Add Planned visits for ``days`` days from ``start``. Safe to run twice."""
	doc = frappe.get_doc("Rental Cleaning Site", site)
	if doc.status != "Active":
		frappe.throw(_("The site is closed"))
	days = cint(days)
	if days < 1 or days > MAX_PLAN_DAYS:
		frappe.throw(_("Choose between 1 and {0} days").format(MAX_PLAN_DAYS))
	made = 0
	for i in range(days):
		day = add_days(getdate(start), i)
		if not due_on(doc, day):
			continue
		if frappe.db.exists(
			"Rental Cleaning Visit",
			{"site": site, "visit_date": day, "kind": "Scheduled", "status": ["!=", "Cancelled"]},
		):
			continue
		add_visit(site, day, "Scheduled")
		made += 1
	return {"created": made}


def add_visit(site: str, day, kind: str = "Scheduled") -> str:
	doc = frappe.get_doc(
		{"doctype": "Rental Cleaning Visit", "site": site, "visit_date": getdate(day), "kind": kind}
	)
	doc.insert()
	return doc.name


def mark_missed(today=None) -> int:
	"""A Planned visit of an earlier day that nobody finished is Missed, with one alert."""
	today = getdate(today or nowdate())
	count = 0
	for name in frappe.get_all(
		"Rental Cleaning Visit",
		filters={"status": "Planned", "visit_date": ["<", today]},
		pluck="name",
	):
		doc = frappe.get_doc("Rental Cleaning Visit", name)
		doc.status = "Missed"
		doc.save()
		events.emit("cleaning_visit_missed", doc)
		count += 1
	return count


def run(today=None) -> dict:
	"""Daily: mark missed visits, then plan the next ``PLAN_AHEAD_DAYS`` days of every active site."""
	today = getdate(today or nowdate())
	missed = mark_missed(today)
	made = 0
	for site in frappe.get_all("Rental Cleaning Site", filters={"status": "Active"}, pluck="name"):
		ok, r = isolate.call(f"cleaning plan {site}", plan, site, today, PLAN_AHEAD_DAYS)
		made += r["created"] if ok else 0
	return {"missed": missed, "planned": made}


# ---------------------------------------------------------------- visit work (F288)
def complete(
	visit: str,
	hours: float = 0,
	notes: str | None = None,
	done: list[str] | None = None,
	uses: list[dict] | None = None,
) -> dict:
	doc = frappe.get_doc("Rental Cleaning Visit", visit)
	if doc.status == "Done":
		return {"status": "Done", "supplies_cost": doc.supplies_cost}  # safe to repeat
	if doc.status == "Cancelled":
		frappe.throw(_("This visit was cancelled"))
	if flt(hours) < 0:
		frappe.throw(_("Hours cannot be negative"))
	site_warehouse = frappe.db.get_value("Rental Cleaning Site", doc.site, "warehouse")
	doc.status = "Done"
	doc.hours = flt(hours)
	if notes:
		doc.notes = notes
	if done:
		doc.checklist_done = "\n".join(done)
	for u in uses or []:
		doc.append(
			"uses",
			{
				"kind": u.get("kind") if u.get("kind") in ("Supply", "Machine") else "Supply",
				"item_name": u.get("item_name"),
				"quantity": flt(u.get("quantity") or 1),
				"unit_cost": flt(u.get("unit_cost")) or _item_cost(u.get("item_code"), site_warehouse),
				"item_code": u.get("item_code") or None,
			},
		)
	doc.save()
	_issue_supplies(doc)
	_housekeeping_task(doc)
	return {"status": "Done", "supplies_cost": doc.supplies_cost}


def _item_cost(item_code, warehouse=None) -> float:
	"""What one unit of a stock item costs: its valuation in the warehouse, else the item's own rates."""
	if not item_code:
		return 0.0
	if warehouse:
		rate = frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "valuation_rate")
		if flt(rate):
			return flt(rate)
	vals = frappe.db.get_value("Item", item_code, ["valuation_rate", "standard_rate"], as_dict=True) or {}
	return flt(vals.get("valuation_rate") or vals.get("standard_rate"))


def _company(site) -> str | None:
	return (
		frappe.db.get_value("Rental Contract", site.contract, "company") if site.contract else None
	) or frappe.db.get_single_value("Rental Settings", "default_company")


def _issue_supplies(visit) -> str | None:
	"""Take the stock items of a finished visit out of the warehouse. Safe to run twice."""
	if visit.stock_entry:
		return visit.stock_entry
	from frappe_rental.services import visit_parts

	site = frappe.get_doc("Rental Cleaning Site", visit.site)
	company = _company(site)
	rows = []
	for u in visit.uses:
		if not (u.item_code and flt(u.quantity) > 0):
			continue
		if not frappe.db.get_value("Item", u.item_code, "is_stock_item"):
			continue
		warehouse = site.warehouse or frappe.db.get_value(
			"Item Default", {"parent": u.item_code, "company": company}, "default_warehouse"
		)
		if not warehouse:
			frappe.throw(_("Choose the supplies warehouse of {0} for {1}").format(site.name, u.item_code))
		rows.append({"item_code": u.item_code, "qty": flt(u.quantity), "s_warehouse": warehouse})
	if not rows:
		return None
	entry = visit_parts.issue_stock(company, rows, _("Cleaning supplies, visit {0}").format(visit.name))
	visit.db_set("stock_entry", entry.name, update_modified=False)
	return entry.name


def _housekeeping_task(visit) -> str | None:
	"""A Done housekeeping task on the site's unit for this visit (once)."""
	site_unit = frappe.db.get_value("Rental Cleaning Site", visit.site, "rental_unit")
	if visit.housekeeping_task or not site_unit:
		return visit.housekeeping_task
	task = frappe.get_doc(
		{
			"doctype": "Rental Housekeeping Task",
			"rental_unit": site_unit,
			"task_type": "Cleaning",
			"status": "Open",
			"notes": _("Cleaning visit {0}").format(visit.name),
		}
	)
	task.flags.ignore_permissions = True  # a record of work the crew just did
	task.insert()
	task.status = "Done"
	task.save()
	visit.db_set("housekeeping_task", task.name, update_modified=False)
	return task.name


def _customer_issue(visit) -> str | None:
	"""Open an ERPNext Issue for the customer when a visit is a complaint (once)."""
	if visit.issue or not visit.customer:
		return visit.issue
	issue = frappe.get_doc(
		{
			"doctype": "Issue",
			"subject": _("Cleaning complaint, visit {0}").format(visit.name),
			"customer": visit.customer,
			"description": _("Score {0} of 5 at {1} on {2}. {3}").format(
				visit.score, visit.site, visit.visit_date, visit.score_note or ""
			),
		}
	)
	issue.flags.ignore_permissions = True  # opened from a permission-checked rating
	issue.insert()
	visit.db_set("issue", issue.name, update_modified=False)
	return issue.name


def score(visit: str, value: int, note: str | None = None, by: str | None = None) -> dict:
	"""Rate a finished visit. A low score is a complaint and raises an alert."""
	doc = frappe.get_doc("Rental Cleaning Visit", visit)
	value = cint(value)
	if not 1 <= value <= 5:
		frappe.throw(_("The score is from 1 to 5"))
	doc.score, doc.score_note, doc.scored_by = value, note, by or frappe.session.user
	doc.save()
	if doc.complaint:
		_customer_issue(doc)
		events.emit("cleaning_low_score", doc)
	return {"score": value, "complaint": cint(doc.complaint)}


# ---------------------------------------------------------------- boards and reports
VISIT_FIELDS = [
	"name",
	"site",
	"visit_date",
	"kind",
	"status",
	"crew",
	"hours",
	"supplies_cost",
	"score",
	"complaint",
	"notes",
	"checklist",
	"checklist_done",
]


def visits(site: str | None = None, status: str | None = None, day=None, limit: int = 200) -> list[dict]:
	filters = {}
	if site:
		filters["site"] = site
	if status:
		filters["status"] = status
	if day:
		filters["visit_date"] = getdate(day)
	rows = frappe.get_all(
		"Rental Cleaning Visit",
		filters=filters,
		fields=VISIT_FIELDS,
		order_by="visit_date desc, creation",
		limit=limit,
	)
	names = {
		s.name: s.site_name for s in frappe.get_all("Rental Cleaning Site", fields=["name", "site_name"])
	}
	for r in rows:
		r["site_name"] = names.get(r.site)
	return rows


def overview(day=None) -> dict:
	day = getdate(day or nowdate())
	today = visits(day=day)
	return {
		"day": day,
		"today": today,
		"missed": visits(status="Missed", limit=50),
		"low_scores": [r for r in visits(status="Done", limit=300) if r.complaint][:20],
	}


def quality(site: str | None = None, months: int = 6) -> list[dict]:
	"""Average score and visit counts per site and month."""
	since = get_first_day(add_months(nowdate(), -(cint(months) - 1)))
	cond = "and v.site=%(site)s" if site else ""
	return frappe.db.sql(
		f"""select v.site, s.site_name, date_format(v.visit_date, '%%Y-%%m') as month,
		count(*) as visits, sum(v.status='Done') as done, sum(v.status='Missed') as missed,
		round(avg(nullif(v.score, 0)), 2) as avg_score, sum(v.complaint) as complaints,
		coalesce(sum(v.supplies_cost), 0) as supplies_cost
		from `tabRental Cleaning Visit` v join `tabRental Cleaning Site` s on s.name = v.site
		where v.visit_date >= %(since)s and v.status != 'Cancelled' {cond}
		group by v.site, s.site_name, month order by month desc, s.site_name""",
		{"since": since, "site": site},
		as_dict=True,
	)


# ---------------------------------------------------------------- billing (F290)
def compute(site: str, start, end) -> dict:
	doc = frappe.get_doc("Rental Cleaning Site", site)
	start, end = getdate(start), getdate(end)
	done = frappe.get_all(
		"Rental Cleaning Visit",
		filters={"site": site, "status": "Done", "visit_date": ["between", [start, end]]},
		fields=["kind", "hours"],
	)
	lines = []
	if doc.billing_basis == "Per square metre":
		regular = flt(doc.rate) * flt(doc.area_sqm)
		lines.append(_("{0} m2 at {1}").format(doc.area_sqm, doc.rate))
	elif doc.billing_basis == "Per hour":
		hours = sum(flt(v.hours) for v in done if v.kind == "Scheduled")
		regular = flt(doc.rate) * hours
		lines.append(_("{0} hours at {1}").format(round(hours, 2), doc.rate))
	else:
		regular = flt(doc.rate)
		lines.append(_("Monthly rate"))
	extra_n = sum(1 for v in done if v.kind == "Extra")
	deep_n = sum(1 for v in done if v.kind == "Deep clean")
	extra = extra_n * flt(doc.extra_visit_rate)
	deep = deep_n * flt(doc.deep_clean_rate)
	if extra_n:
		lines.append(_("{0} extra visits").format(extra_n))
	if deep_n:
		lines.append(_("{0} deep cleans").format(deep_n))
	return {
		"site": site,
		"regular": flt(regular, 2),
		"extra": flt(extra, 2),
		"deep": flt(deep, 2),
		"net": flt(regular + extra + deep, 2),
		"lines": lines,
	}


def bill(site: str, start, end, today=None) -> dict:
	"""Bill a finished period once (safe to repeat)."""
	today, start, end = getdate(today or nowdate()), getdate(start), getdate(end)
	if end >= today:
		frappe.throw(_("Only a finished period can be billed"))
	existing = frappe.db.get_value("Rental Cleaning Billing", {"site": site, "period_start": start}, "name")
	if existing:
		return {
			"name": existing,
			"repeat": True,
			"event": frappe.db.get_value("Rental Cleaning Billing", existing, "billable_event"),
		}
	doc = frappe.get_doc("Rental Cleaning Site", site)
	if not doc.contract:
		frappe.throw(_("Link the site to a contract before billing it"))
	r = compute(site, start, end)
	event = None
	if r["net"] > 0:
		event = billable_events.add(
			None,
			"Timesheet",
			r["net"],
			_("Cleaning {0}, {1} to {2}: {3}").format(doc.site_name, start, end, "; ".join(r["lines"])),
			event_date=end,
			contract=doc.contract,
		)
	row = frappe.get_doc(
		{
			"doctype": "Rental Cleaning Billing",
			"site": site,
			"period_start": start,
			"period_end": end,
			"regular_amount": r["regular"],
			"extra_amount": r["extra"],
			"deep_amount": r["deep"],
			"net_amount": r["net"],
			"billable_event": event,
			"lines": "\n".join(r["lines"]),
		}
	)
	row.insert()
	return {"name": row.name, "repeat": False, "event": event, **r}


def bill_month(today=None) -> int:
	"""Daily: bill last month for every active site with a contract and a rate (once each)."""
	today = getdate(today or nowdate())
	start = get_first_day(add_months(get_first_day(today), -1))
	end = get_last_day(start)
	done = 0
	for s in frappe.get_all(
		"Rental Cleaning Site",
		filters={"status": "Active", "contract": ["is", "set"], "rate": [">", 0]},
		pluck="name",
	):
		if frappe.db.exists("Rental Cleaning Billing", {"site": s, "period_start": start}):
			continue
		ok, _r = isolate.call(f"cleaning billing {s}", bill, s, start, end, today)
		done += 1 if ok else 0
	return done


def margin(site: str, start, end) -> dict:
	"""Billed less supplies cost for a period (the cost of people is not counted here)."""
	r = compute(site, start, end)
	cost = frappe.db.sql(
		"""select coalesce(sum(supplies_cost), 0) from `tabRental Cleaning Visit`
		where site=%s and status='Done' and visit_date between %s and %s""",
		(site, getdate(start), getdate(end)),
	)[0][0]
	return {"billed": r["net"], "supplies_cost": flt(cost, 2), "margin": flt(r["net"] - flt(cost), 2)}


def my_sites(customer: str, contract: str | None = None) -> list[dict]:
	"""What a customer sees: their sites (of one contract when given), recent visits and scores."""
	out = []
	filters = {"customer": customer}
	if contract:
		filters["contract"] = contract
	for s in frappe.get_all(
		"Rental Cleaning Site",
		filters=filters,
		fields=["name", "site_name", "contract", "frequency", "area_sqm"],
	):
		s["visits"] = frappe.get_all(
			"Rental Cleaning Visit",
			filters={"site": s.name, "status": ["in", ["Done", "Missed"]]},
			fields=["name", "visit_date", "kind", "status", "score"],
			order_by="visit_date desc",
			limit=10,
		)
		out.append(s)
	return out
