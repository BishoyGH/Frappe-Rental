"""Credit balance on a customer account (F043).

One ledger, Rental Credit Entry: positive rows add credit (a manual goodwill credit, a refund kept as credit,
a redeemed gift card, loyalty points, a referral reward) and negative rows use it. The balance is the sum, so
it can be audited and never edited in place. A debit can never take the balance below zero.
"""

import frappe
from frappe import _
from frappe.utils import flt

DOCTYPE = "Rental Credit Entry"
KINDS = ("Manual", "Refund", "Gift Card", "Loyalty", "Referral", "Applied", "Expired", "Adjustment")


def validate_credit_entry(doc) -> None:
	if doc.kind not in KINDS:
		frappe.throw(_("Unknown credit type"))
	if not flt(doc.amount):
		frappe.throw(_("Amount cannot be zero"))
	if not doc.is_new():
		frappe.throw(_("Credit entries cannot be changed; add a new entry instead"))
	if flt(doc.amount) < 0 and balance(doc.customer) + flt(doc.amount) < -0.005:
		frappe.throw(_("Not enough credit: balance is {0}").format(balance(doc.customer)))


def balance(customer: str) -> float:
	total = frappe.db.sql("select sum(amount) from `tabRental Credit Entry` where customer = %s", customer)
	return flt(total[0][0] if total else 0, 2)


def add(customer: str, amount: float, kind: str = "Manual", reference=None, note=None) -> str:
	"""Add (or, with a negative ``amount``, use) credit. ``reference`` is a document, to keep a trail."""
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"customer": customer,
			"amount": flt(amount, 2),
			"kind": kind,
			"reference_doctype": reference.doctype if reference else None,
			"reference_name": reference.name if reference else None,
			"note": note,
		}
	)
	doc.flags.ignore_permissions = (
		True  # callers (the API layer) check who may do this; customers cannot write ledgers
	)
	doc.insert()
	return doc.name


def add_once(customer, amount, kind, reference, note=None) -> str | None:
	"""Like ``add``, but a second call for the same reference and kind does nothing (idempotent)."""
	if frappe.db.exists(
		DOCTYPE,
		{
			"customer": customer,
			"kind": kind,
			"reference_doctype": reference.doctype,
			"reference_name": reference.name,
		},
	):
		return None
	return add(customer, amount, kind, reference, note)


def apply(customer: str, amount: float, reference=None, note=None) -> dict:
	"""Use up to ``amount`` of the customer's credit. Returns what was applied and what is left to pay."""
	amount = flt(amount, 2)
	if amount <= 0:
		frappe.throw(_("Amount must be greater than zero"))
	used = min(amount, balance(customer))
	if used > 0:
		add(customer, -used, "Applied", reference, note)
	return {"applied": used, "remaining": flt(amount - used, 2), "balance": balance(customer)}


def statement(customer: str, limit: int = 50) -> dict:
	rows = frappe.get_all(
		DOCTYPE,
		filters={"customer": customer},
		fields=["name", "amount", "kind", "reference_doctype", "reference_name", "note", "creation"],
		order_by="creation desc, name desc",
		limit_page_length=min(max(int(limit or 50), 1), 200),
	)
	return {"customer": customer, "balance": balance(customer), "entries": rows}


# --- Auto-apply to new invoices (F043 follow-up) ------------------------------------------------------------


def _auto_apply_on() -> bool:
	return bool(frappe.db.get_single_value("Rental Settings", "auto_apply_credit"))


def invoice_before_insert(doc, method=None) -> None:
	"""Take the customer's credit off a new rental invoice as a discount (setting-controlled, never below zero).

	Only invoices of a rental booking are touched. The ledger entry is written in ``invoice_after_insert`` once
	the invoice has a name.
	"""
	if not doc.get("rental_booking") or doc.get("is_return") or not _auto_apply_on():
		return
	if flt(doc.get("discount_amount")):
		return  # someone set a discount on purpose: leave the invoice alone
	available = balance(doc.customer)
	if available <= 0:
		return
	doc.calculate_taxes_and_totals()
	used = min(available, flt(doc.grand_total, 2))
	if used <= 0:
		return
	doc.apply_discount_on = "Grand Total"
	doc.discount_amount = used
	doc.flags.rental_credit_used = used


def invoice_after_insert(doc, method=None) -> None:
	used = flt(doc.flags.get("rental_credit_used"))
	if used > 0:
		add_once(doc.customer, -used, "Applied", doc, _("Applied to invoice {0}").format(doc.name))


def invoice_on_cancel(doc, method=None) -> None:
	"""A cancelled invoice gives the credit it took back (once)."""
	row = frappe.db.get_value(
		DOCTYPE,
		{"kind": "Applied", "reference_doctype": "Sales Invoice", "reference_name": doc.name},
		"amount",
	)
	if row:
		add_once(doc.customer, -flt(row), "Refund", doc, _("Invoice {0} cancelled").format(doc.name))
