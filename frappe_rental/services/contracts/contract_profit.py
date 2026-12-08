"""Profitability per contract (F333): revenue against parts and wages, with a monthly trend.

- Revenue: base net total of submitted Sales Invoices for the contract (invoices of its bookings, and the
  invoices that carried its contract-level billable events), by posting date.
- Parts: stock issued on visits (Issued Rental Visit Parts, at the item's valuation rate, by visit date) and
  cleaning supplies cost of the contract's cleaning sites (done visits).
- Wages: for the contract's guarding posts, worked shifts, using the guard's payroll Timesheet costing when it has
  one, else hours at the guard's cost rate.

Money is in the company currency of the invoices. Margin is revenue less parts and wages.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate

from frappe_rental.services.guarding import guard_billing
from frappe_rental.services.machines import spare_parts


def _month(d) -> str:
	return getdate(d).strftime("%Y-%m")


def _invoices(contract: str) -> list[str]:
	bookings = frappe.get_all("Rental Booking", filters={"rental_contract": contract}, pluck="name")
	names = set(
		frappe.get_all(
			"Sales Invoice",
			filters={"rental_booking": ["in", bookings or [""]], "docstatus": 1},
			pluck="name",
		)
	)
	names |= {
		n
		for n in frappe.get_all(
			"Rental Billable Event",
			filters={"rental_contract": contract, "sales_invoice": ["is", "set"]},
			pluck="sales_invoice",
		)
	}
	return list(names)


def revenue(contract: str, start, end) -> dict[str, float]:
	out: dict[str, float] = {}
	invoices = _invoices(contract)
	if not invoices:
		return out
	for si in frappe.get_all(
		"Sales Invoice",
		filters={"name": ["in", invoices], "docstatus": 1, "posting_date": ["between", [start, end]]},
		fields=["posting_date", "base_net_total"],
	):
		key = _month(si.posting_date)
		out[key] = out.get(key, 0.0) + flt(si.base_net_total)
	return out


def parts(contract: str, start, end) -> dict[str, float]:
	out: dict[str, float] = {}
	bookings = frappe.get_all("Rental Booking", filters={"rental_contract": contract}, pluck="name")
	for p in frappe.get_all(
		"Rental Visit Part",
		filters={
			"rental_booking": ["in", bookings or [""]],
			"status": "Issued",
			"visit_date": ["between", [start, end]],
		},
		fields=["item_code", "qty", "warehouse", "visit_date"],
	):
		cost = flt(p.qty) * spare_parts.valuation_rate(p.item_code, p.warehouse)
		out[_month(p.visit_date)] = out.get(_month(p.visit_date), 0.0) + cost
	sites = frappe.get_all("Rental Cleaning Site", filters={"contract": contract}, pluck="name")
	for v in frappe.get_all(
		"Rental Cleaning Visit",
		filters={"site": ["in", sites or [""]], "status": "Done", "visit_date": ["between", [start, end]]},
		fields=["visit_date", "supplies_cost"],
	):
		out[_month(v.visit_date)] = out.get(_month(v.visit_date), 0.0) + flt(v.supplies_cost)
	return out


def wages(contract: str, start, end) -> dict[str, float]:
	out: dict[str, float] = {}
	posts = frappe.get_all("Rental Post", filters={"contract": contract}, pluck="name")
	if not posts:
		return out
	for s in frappe.get_all(
		"Rental Shift",
		filters={
			"post": ["in", posts],
			"status": ["in", list(guard_billing.WORKED)],
			"guard": ["is", "set"],
			"shift_date": ["between", [start, end]],
		},
		fields=["name", "guard", "shift_date", "check_in", "check_out", "starts_at", "ends_at", "timesheet"],
	):
		cost = 0.0
		if s.timesheet:
			ts = frappe.db.get_value(
				"Timesheet", s.timesheet, ["docstatus", "total_costing_amount"], as_dict=True
			)
			if ts and ts.docstatus == 1:
				cost = flt(ts.total_costing_amount)
		if not cost:
			cost = guard_billing._hours(s) * flt(frappe.db.get_value("Rental Guard", s.guard, "rate"))
		out[_month(s.shift_date)] = out.get(_month(s.shift_date), 0.0) + cost
	return out


def report(contract: str, start, end) -> dict:
	"""Totals and a month by month trend. Needs read rights on the contract."""
	if not frappe.has_permission("Rental Contract", "read", contract):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	first, last = getdate(start), getdate(end)
	if last < first:
		frappe.throw(_("The period must end after it starts"))
	rev, prt, wag = revenue(contract, first, last), parts(contract, first, last), wages(contract, first, last)
	trend = []
	for m in sorted(set(rev) | set(prt) | set(wag)):
		r, p, w = flt(rev.get(m), 2), flt(prt.get(m), 2), flt(wag.get(m), 2)
		trend.append({"month": m, "revenue": r, "parts": p, "wages": w, "margin": flt(r - p - w, 2)})
	revenue_total = flt(sum(t["revenue"] for t in trend), 2)
	parts_total = flt(sum(t["parts"] for t in trend), 2)
	wages_total = flt(sum(t["wages"] for t in trend), 2)
	margin = flt(revenue_total - parts_total - wages_total, 2)
	return {
		"contract": contract,
		"revenue": revenue_total,
		"parts": parts_total,
		"wages": wages_total,
		"margin": margin,
		"margin_pct": flt(margin / revenue_total * 100, 1) if revenue_total else None,
		"trend": trend,
	}


def overview(start, end, limit: int = 100) -> list[dict]:
	"""Every contract with activity in the period, worst margin first."""
	rows = []
	for name in frappe.get_list("Rental Contract", filters={"docstatus": ["<", 2]}, pluck="name", limit=1000):
		r = report(name, start, end)
		if r["trend"]:
			r["customer"] = frappe.db.get_value("Rental Contract", name, "customer")
			rows.append(r)
	return sorted(rows, key=lambda r: r["margin"])[: max(1, min(int(limit), 500))]
