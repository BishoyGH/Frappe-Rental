"""Rent escalation by index with a notice letter (F051).

``preview`` shows the new rates for an index percentage (billing plan amount and allocation contract rates),
and the notice letter text for the customer. ``apply`` raises those rates, records it on the contract as an
amendment (``indexation_percent`` changes to the applied index) and fires ``rent_escalation_notice`` once per
effective date, so the customer is told through the usual Notification or webhook. Safe to run twice for the
same effective date.
"""

import frappe
from frappe import _
from frappe.utils import flt, formatdate, getdate

from frappe_rental.services.contracts import contracts
from frappe_rental.services.operations import events

RUNNING = ("Active", "Ending")


def _plan(doc, percent) -> list[dict]:
	factor = 1 + flt(percent) / 100
	rows = []
	for row in doc.get("billing_plan") or []:
		if flt(row.period_amount):
			rows.append(
				{
					"label": _("{0} billing amount").format(_(row.frequency or "")),
					"current": flt(row.period_amount),
					"proposed": flt(row.period_amount * factor, 2),
				}
			)
	for row in doc.get("allocations") or []:
		if row.status in ("Reserved", "Active") and flt(row.rate_override):
			rows.append(
				{
					"label": _("Rate for {0}").format(row.rental_unit or row.rental_item),
					"current": flt(row.rate_override),
					"proposed": flt(row.rate_override * factor, 2),
				}
			)
	return rows


def _check(doc, percent) -> float:
	percent = flt(percent)
	if not -50 <= percent <= 100 or not percent:
		frappe.throw(_("Index must be a non-zero percentage between -50 and 100"))
	if doc.status not in RUNNING:
		frappe.throw(_("Only a running contract is escalated"))
	return percent


def notice_letter(doc, percent, effective_date, rows) -> str:
	lines = "".join(
		f"<li>{frappe.utils.escape_html(r['label'])}: {r['current']} &rarr; {r['proposed']}</li>"
		for r in rows
	)
	return (
		f"<p>{_('Dear {0}').format(frappe.utils.escape_html(doc.customer))},</p>"
		f"<p>{_('Under contract {0} your rent changes by {1}% from {2}.').format(doc.name, flt(percent), formatdate(effective_date))}</p>"
		f"<ul>{lines}</ul>"
	)


def preview(doc, percent, effective_date) -> dict:
	percent = _check(doc, percent)
	rows = _plan(doc, percent)
	if not rows:
		frappe.throw(_("The contract has no rates to escalate"))
	return {
		"contract": doc.name,
		"percent": percent,
		"effective_date": str(getdate(effective_date)),
		"changes": rows,
		"letter": notice_letter(doc, percent, effective_date, rows),
	}


def apply(doc, percent, effective_date) -> dict:
	out = preview(doc, percent, effective_date)
	key = out["effective_date"]
	if frappe.db.exists(
		"Rental Event Log", {"event_key": f"rent_escalation_notice:{doc.doctype}:{doc.name}:{key}"}
	):
		return {**out, "applied": False}
	factor = 1 + out["percent"] / 100
	for row in doc.billing_plan or []:
		if flt(row.period_amount):
			row.period_amount = flt(row.period_amount * factor, 2)
	for row in doc.allocations or []:
		if row.status in ("Reserved", "Active") and flt(row.rate_override):
			row.rate_override = flt(row.rate_override * factor, 2)
	contracts.amend(
		doc,
		_("Rent escalation by index {0}%").format(out["percent"]),
		effective_date,
		{"indexation_percent": out["percent"]},
	)
	events.emit(
		"rent_escalation_notice", doc, key=key, extra={"percent": out["percent"], "letter": out["letter"]}
	)
	return {**out, "applied": True}
