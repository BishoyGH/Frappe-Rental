"""Deposit waiver fee (F067): pay a small non-refundable fee instead of leaving a security deposit.

A Rental Deposit Rule with ``waiver_percent`` above zero offers the choice. When a booking has
``deposit_waived`` set, its deposit is zero and a manual charge row "Deposit waiver" carries the fee: that
percent of the rent and the other charges. The row flows into the Sales Order and the invoices like any other
charge, and is recalculated every time the booking is priced, so a date change keeps it right.
"""

import frappe
from frappe import _
from frappe.utils import flt

CHARGE_NAME = "Deposit waiver"


def percent(rental_type: str) -> float:
	rule = frappe.db.get_value("Rental Type", rental_type, "deposit_rule")
	return flt(frappe.db.get_value("Rental Deposit Rule", rule, "waiver_percent")) if rule else 0.0


def charge() -> str:
	"""The Rental Charge the fee row links to (made once; the amount on it is a placeholder, each booking row carries its own)."""
	name = frappe.db.get_value("Rental Charge", {"charge_name": CHARGE_NAME})
	if name:
		return name
	doc = frappe.get_doc(
		{"doctype": "Rental Charge", "charge_name": CHARGE_NAME, "charge_type": "Fixed", "amount": 1}
	)
	doc.flags.ignore_permissions = True  # a system record used only by this feature
	doc.insert()
	return doc.name


def sync(doc, precision: int) -> None:
	"""Keep the fee row and the flag in line with the rule. Called from ``booking.apply_pricing``."""
	waiver = frappe.db.get_value("Rental Charge", {"charge_name": CHARGE_NAME})
	kept = [c for c in doc.charges if not (waiver and c.charge == waiver)]
	pct = percent(doc.rental_type) if doc.get("deposit_waived") else 0.0
	if doc.get("deposit_waived") and not pct:
		if doc.is_new():
			frappe.throw(_("A deposit waiver is not offered for {0}").format(doc.rental_type))
		doc.deposit_waived = 0  # the rule changed after booking: fall back to the normal deposit
	if not pct:
		doc.set("charges", [c.as_dict() for c in kept])
		return
	base = sum(flt(line.amount) for line in doc.lines) + sum(flt(c.amount) for c in kept)
	doc.set("charges", [c.as_dict() for c in kept])
	doc.append(
		"charges",
		{
			"charge": charge(),
			"description": _("Deposit waiver"),
			"amount": flt(base * pct / 100, precision),
			"is_manual": 1,
		},
	)
