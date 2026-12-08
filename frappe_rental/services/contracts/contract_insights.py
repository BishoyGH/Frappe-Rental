"""Contract insights: renewal pipeline (F240) and plain-language summaries for customers (F249)."""

import frappe
from frappe import _
from frappe.utils import add_months, date_diff, flt, getdate, now_datetime

LIVE = ("Active", "Ending", "Suspended")


def renewal_pipeline(today=None, months: int = 12) -> dict:
	"""Contracts that end within ``months``, per end month, with the renewal path (auto-renew or not)."""
	today = getdate(today or now_datetime())
	horizon = add_months(today, max(1, min(int(months), 36)))
	rows = frappe.get_all(
		"Rental Contract",
		filters={
			"status": ["in", LIVE],
			"open_ended": 0,
			"end_date": ["between", [today, horizon]],
		},
		fields=["name", "customer", "end_date", "auto_renew", "notice_period_days", "status"],
		order_by="end_date asc",
	)
	by_month: dict[str, dict] = {}
	for r in rows:
		r["days_left"] = date_diff(r.end_date, today)
		key = str(r.end_date)[:7]
		bucket = by_month.setdefault(key, {"month": key, "ending": 0, "auto_renew": 0})
		bucket["ending"] += 1
		bucket["auto_renew"] += 1 if r.auto_renew else 0
	return {"months": list(by_month.values()), "contracts": rows}


def summary(name: str) -> str:
	"""A short description of the contract in the customer's own terms, built from its fields."""
	doc = frappe.get_doc("Rental Contract", name)
	lines = [
		_("Contract {0} with {1}.").format(doc.name, doc.customer),
		_("It starts on {0}.").format(doc.start_date),
	]
	if doc.open_ended:
		lines.append(_("It has no fixed end date."))
	elif doc.end_date:
		lines.append(_("It ends on {0}.").format(doc.end_date))
	if doc.auto_renew:
		lines.append(
			_("It renews automatically for {0} months unless you give {1} days notice.").format(
				doc.renewal_term_months or 0, doc.notice_period_days or 0
			)
		)
	elif doc.notice_period_days:
		lines.append(_("Ending it needs {0} days notice.").format(doc.notice_period_days))
	if flt(doc.early_termination_fee):
		lines.append(_("Ending early costs {0} {1}.").format(flt(doc.early_termination_fee, 2), doc.currency))
	if flt(doc.damage_liability_cap):
		lines.append(
			_("Your liability for damage is capped at {0} {1}.").format(
				flt(doc.damage_liability_cap, 2), doc.currency
			)
		)
	if doc.sla_response_hours:
		lines.append(_("We respond to service requests within {0} hours.").format(doc.sla_response_hours))
	return " ".join(lines)
