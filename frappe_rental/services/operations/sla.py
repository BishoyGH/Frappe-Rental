"""Service level tracking and credit for missed SLA (F233).

Visits already carry response and resolution deadlines and an ``sla_breached`` flag (T46). ``report`` counts
visits met and missed per contract. ``apply_credits`` turns each breached visit into customer credit: the
contract's ``sla_credit_percent`` of one billing period (the billing plan row's period amount). It writes one
credit entry per breached visit and never twice (``credit.add_once``), so it can run daily.
"""

import frappe
from frappe import _
from frappe.utils import flt

from frappe_rental.services.core import credit

SIGNED = ("Active", "Suspended", "Ending", "Ended")


def _contract(name):
	doc = frappe.get_doc("Rental Contract", name)
	if not frappe.has_permission("Rental Contract", "read", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return doc


def credit_per_breach(doc) -> float:
	pct = flt(doc.get("sla_credit_percent"))
	period = sum(flt(r.period_amount) for r in doc.get("billing_plan") or [])
	return flt(period * pct / 100, 2)


def report(name: str) -> dict:
	doc = _contract(name)
	rows = [r for r in doc.get("visits") or [] if r.visit_type == "Service request" or r.sla_breached]
	done = [r for r in rows if r.status == "Done"]
	breached = [r for r in rows if r.sla_breached]
	return {
		"contract": doc.name,
		"sla_response_hours": doc.sla_response_hours,
		"sla_resolution_hours": doc.sla_resolution_hours,
		"requests": len(rows),
		"completed": len(done),
		"breached": len(breached),
		"met_percent": flt(100 * (len(rows) - len(breached)) / len(rows), 1) if rows else 100.0,
		"credit_per_breach": credit_per_breach(doc),
		"credited": sum(
			1
			for r in breached
			if frappe.db.exists(
				credit.DOCTYPE,
				{"kind": "Manual", "reference_doctype": "Rental Contract Visit", "reference_name": r.name},
			)
		),
	}


def apply_credits(name: str) -> dict:
	"""Credit the customer for breached visits that have no credit yet. Returns counts and the amount."""
	doc = _contract(name)
	if doc.status not in SIGNED:
		frappe.throw(_("Only a signed contract earns SLA credit"))
	amount = credit_per_breach(doc)
	if amount <= 0:
		return {"credited": 0, "amount": 0.0}
	count = 0
	for row in doc.get("visits") or []:
		if not row.sla_breached:
			continue
		ref = frappe._dict(doctype="Rental Contract Visit", name=row.name)
		if credit.add_once(
			doc.customer,
			amount,
			"Manual",
			ref,
			_("SLA credit for visit {0} on {1}").format(row.name, doc.name),
		):
			count += 1
	return {"credited": count, "amount": flt(count * amount, 2)}
