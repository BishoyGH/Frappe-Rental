"""Anomaly alerts (F246): discount abuse and unusually large refunds.

The daily ``run`` looks at the last ``days`` days and emits one ``anomaly_detected`` event per finding, so staff
alerts, Notifications and webhooks pick it up like any other event, and a finding never fires twice.

- Discount: a booking line whose discount percentage is at or above Rental Settings "Flag discounts from".
- Refund: a deposit refund of at least Rental Settings "Flag refunds above" times the average refund. Needs at
  least ``MIN_SAMPLE`` refunds before judging, so a new site does not flag its first refunds.
"""

import frappe
from frappe.utils import add_days, flt, getdate, nowdate

from frappe_rental.services.operations import events

MIN_SAMPLE = 5


def _setting(name, default):
	value = frappe.db.get_single_value("Rental Settings", name)
	return flt(value) if value not in (None, "") else default


def discount_findings(since) -> list[dict]:
	threshold = _setting("anomaly_discount_pct", 30.0)
	if threshold <= 0:
		return []
	rows = frappe.db.sql(
		"""select b.name as booking, l.name as line, l.discount_pct, b.customer
		from `tabRental Booking Line` l join `tabRental Booking` b on b.name = l.parent
		where b.docstatus < 2 and b.creation >= %s and l.discount_pct >= %s""",
		(since, threshold),
		as_dict=True,
	)
	return [
		{
			"kind": "discount",
			"doctype": "Rental Booking",
			"name": r.booking,
			"key": r.line,
			"detail": f"{flt(r.discount_pct):g}% discount",
		}
		for r in rows
	]


def refund_findings(since) -> list[dict]:
	factor = _setting("anomaly_refund_factor", 3.0)
	if factor <= 0:
		return []
	rows = frappe.db.sql(
		"""select e.name, e.parent as deposit, e.amount from `tabRental Deposit Entry` e
		where e.action = 'Refund' and e.parenttype = 'Rental Deposit'""",
		as_dict=True,
	)
	if len(rows) < MIN_SAMPLE:
		return []
	average = sum(flt(r.amount) for r in rows) / len(rows)
	recent = {
		r.name
		for r in frappe.get_all(
			"Rental Deposit Entry", {"action": "Refund", "creation": [">=", since]}, ["name"]
		)
	}
	return [
		{
			"kind": "refund",
			"doctype": "Rental Deposit",
			"name": r.deposit,
			"key": r.name,
			"detail": f"refund {flt(r.amount):g} against an average of {average:.2f}",
		}
		for r in rows
		if r.name in recent and flt(r.amount) >= factor * average
	]


def run(today=None, days: int = 1) -> list[str]:
	since = add_days(getdate(today or nowdate()), -max(1, days))
	raised = []
	for item in discount_findings(since) + refund_findings(since):
		doc = frappe.get_doc(item["doctype"], item["name"])
		log = events.emit(
			"anomaly_detected", doc, key=item["key"], extra={"kind": item["kind"], "detail": item["detail"]}
		)
		if log:
			raised.append(log)
	return raised
