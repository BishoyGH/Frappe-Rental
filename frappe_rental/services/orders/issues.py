"""Damage and incidents (R053) are native Issues with the order and unit attached.

A damage can carry a charge. It waits as an unapproved Billable Event until a manager approves it, like extra
use does (`usage.approve`), so nothing reaches an invoice unreviewed.
"""

import frappe
from frappe import _
from frappe.utils import flt

from frappe_rental.services.billing import billable_events
from frappe_rental.services.operations import events

KINDS = ("Damage", "Incident")


def report(
	order: str,
	subject: str,
	unit: str | None = None,
	kind: str = "Damage",
	description: str | None = None,
	photo: str | None = None,
	charge: float | None = None,
) -> str:
	if kind not in KINDS:
		frappe.throw(_("Kind must be Damage or Incident"))
	if not (subject or "").strip():
		frappe.throw(_("Say what happened"))
	customer = frappe.db.get_value("Rental Order", order, "customer")
	if not customer:
		frappe.throw(_("Unknown order {0}").format(order))
	issue = frappe.get_doc(
		{
			"doctype": "Issue",
			"subject": subject.strip()[:140],
			"customer": customer,
			"description": description or subject,
			"rental_order": order,
			"rental_unit": unit,
			"rental_photo": photo,
		}
	)
	issue.insert()
	if flt(charge) > 0:
		billable_events.add(
			order, "Damage", flt(charge), description=subject, source=issue, rental_unit=unit, approved=0
		)
	events.emit("damage_reported" if kind == "Damage" else "issue_reported", issue)
	return issue.name
