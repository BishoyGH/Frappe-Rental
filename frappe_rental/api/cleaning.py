"""Cleaning API (F285 to F290): crews, sites, visits, supplies, quality score, billing.

Checks permissions and input, then calls ``services/cleaning/cleaning.py``.
"""

import frappe
from frappe import _

from frappe_rental.services.cleaning import cleaning
from frappe_rental.services.setup.idempotency import idempotent

CREW_FIELDS = ["name", "crew_name", "supervisor", "phone", "status"]
SITE_FIELDS = [
	"name",
	"site_name",
	"customer",
	"contract",
	"crew",
	"area_sqm",
	"service_type",
	"status",
	"address",
	"checklist",
	"frequency",
	"weekdays",
	"day_of_month",
	"start_date",
	"end_date",
	"billing_basis",
	"rate",
	"extra_visit_rate",
	"deep_clean_rate",
]


def _can(doctype: str, ptype: str = "read", name: str | None = None) -> None:
	if not frappe.has_permission(doctype, ptype, name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _values(values, allowed: list[str]) -> dict:
	values = frappe.parse_json(values) if isinstance(values, str) else (values or {})
	return {k: v for k, v in values.items() if k in allowed and k != "name"}


@frappe.whitelist(methods=["GET", "POST"])
def crews() -> list[dict]:
	_can("Rental Cleaning Crew")
	rows = frappe.get_all("Rental Cleaning Crew", fields=CREW_FIELDS, order_by="crew_name", limit=200)
	for r in rows:
		r["members"] = frappe.get_all(
			"Rental Cleaning Crew Member",
			filters={"parent": r.name},
			fields=["member_name", "phone", "member_role"],
			order_by="idx",
		)
	return rows


@frappe.whitelist(methods=["POST"])
@idempotent
def save_crew(values: dict | str, name: str | None = None) -> str:
	data = _values(values, CREW_FIELDS + ["members"])
	if name:
		_can("Rental Cleaning Crew", "write", name)
		doc = frappe.get_doc("Rental Cleaning Crew", name)
		doc.update(data)
		doc.save()
	else:
		_can("Rental Cleaning Crew", "create")
		doc = frappe.get_doc({"doctype": "Rental Cleaning Crew", **data})
		doc.insert()
	return doc.name


@frappe.whitelist(methods=["GET", "POST"])
def sites(status: str | None = None) -> list[dict]:
	_can("Rental Cleaning Site")
	filters = {"status": status} if status else {}
	return frappe.get_all(
		"Rental Cleaning Site", filters=filters, fields=SITE_FIELDS, order_by="site_name", limit=500
	)


@frappe.whitelist(methods=["POST"])
@idempotent
def save_site(values: dict | str, name: str | None = None) -> str:
	data = _values(values, SITE_FIELDS)
	if name:
		_can("Rental Cleaning Site", "write", name)
		doc = frappe.get_doc("Rental Cleaning Site", name)
		doc.update(data)
		doc.save()
	else:
		_can("Rental Cleaning Site", "create")
		doc = frappe.get_doc({"doctype": "Rental Cleaning Site", **data})
		doc.insert()
	return doc.name


@frappe.whitelist(methods=["POST"])
@idempotent
def plan(site: str, start: str, days: int = 14) -> dict:
	_can("Rental Cleaning Site", "write", site)
	return cleaning.plan(site, start, int(days))


@frappe.whitelist(methods=["POST"])
@idempotent
def add_visit(site: str, day: str, kind: str = "Extra") -> str:
	_can("Rental Cleaning Visit", "create")
	if kind not in ("Scheduled", "Extra", "Deep clean"):
		frappe.throw(_("Unknown visit kind"))
	return cleaning.add_visit(site, day, kind)


@frappe.whitelist(methods=["GET", "POST"])
def visits(site: str | None = None, status: str | None = None, day: str | None = None) -> list[dict]:
	_can("Rental Cleaning Visit")
	return cleaning.visits(site or None, status or None, day or None)


@frappe.whitelist(methods=["GET", "POST"])
def overview(day: str | None = None) -> dict:
	_can("Rental Cleaning Visit")
	return cleaning.overview(day)


@frappe.whitelist(methods=["POST"])
@idempotent
def complete_visit(
	visit: str,
	hours: float = 0,
	notes: str | None = None,
	done: list | str | None = None,
	uses: list | str | None = None,
) -> dict:
	_can("Rental Cleaning Visit", "write", visit)
	done = frappe.parse_json(done) if isinstance(done, str) else done
	uses = frappe.parse_json(uses) if isinstance(uses, str) else uses
	return cleaning.complete(visit, float(hours or 0), notes, done, uses)


@frappe.whitelist(methods=["POST"])
@idempotent
def score_visit(visit: str, score: int, note: str | None = None) -> dict:
	_can("Rental Cleaning Visit", "write", visit)
	return cleaning.score(visit, int(score), note)


@frappe.whitelist(methods=["GET", "POST"])
def quality(site: str | None = None, months: int = 6) -> list[dict]:
	_can("Rental Cleaning Visit")
	return cleaning.quality(site or None, int(months))


@frappe.whitelist(methods=["GET", "POST"])
def billing_preview(site: str, start: str, end: str) -> dict:
	_can("Rental Cleaning Site", "read", site)
	_can("Rental Cleaning Billing")
	return {**cleaning.compute(site, start, end), **cleaning.margin(site, start, end)}


@frappe.whitelist(methods=["POST"])
@idempotent
def bill_period(site: str, start: str, end: str) -> dict:
	_can("Rental Cleaning Site", "write", site)
	_can("Rental Cleaning Billing", "create")
	return cleaning.bill(site, start, end)


@frappe.whitelist(methods=["GET", "POST"])
def billing_history(site: str) -> list[dict]:
	_can("Rental Cleaning Billing")
	return frappe.get_all(
		"Rental Cleaning Billing",
		filters={"site": site},
		fields=[
			"name",
			"period_start",
			"period_end",
			"regular_amount",
			"extra_amount",
			"deep_amount",
			"net_amount",
			"billable_event",
		],
		order_by="period_start desc",
		limit=24,
	)
