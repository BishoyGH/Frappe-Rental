"""Journal export for accounting systems outside ERPNext (F143).

Reads the general ledger lines of the Sales Invoices that rental billing created (the invoice or one of its items
carries a ``rental_booking``) and writes them as CSV in one of three layouts: ``generic`` (one row per ledger line), ``xero``
(Xero's manual journal import) or ``quickbooks`` (QuickBooks Online journal entry import). Every layout keeps debits
and credits balanced per invoice. Only submitted, non-cancelled invoices are exported.
"""

import csv
import io

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate

FORMATS = ("generic", "xero", "quickbooks")
MAX_ROWS = 20000


def _check(from_date, to_date, fmt):
	if fmt not in FORMATS:
		frappe.throw(_("Unknown export format"))
	start, end = getdate(from_date), getdate(to_date)
	if end < start:
		frappe.throw(_("The end date is before the start date"))
	if (end - start).days > 366:
		frappe.throw(_("Choose a period of at most one year"))
	return start, end


def _require_read():
	for doctype in ("Sales Invoice", "GL Entry"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)


def rental_invoices(start, end, company=None) -> list:
	"""Submitted invoices in the period that rental billing created (booking on the invoice or on an item row)."""
	names = set(frappe.get_all("Sales Invoice", filters={"rental_booking": ["is", "set"]}, pluck="name"))
	names |= set(
		frappe.get_all("Sales Invoice Item", filters={"rental_booking": ["is", "set"]}, pluck="parent")
	)
	if not names:
		return []
	filters = {"name": ["in", list(names)], "docstatus": 1, "posting_date": ["between", [start, end]]}
	if company:
		filters["company"] = company
	return frappe.get_all(
		"Sales Invoice",
		filters=filters,
		fields=["name", "posting_date", "customer", "company", "currency"],
		order_by="posting_date asc, name asc",
	)


def journal_lines(from_date, to_date, company=None) -> list[dict]:
	"""Ledger lines of the period's rental invoices, oldest first."""
	start, end = _check(from_date, to_date, "generic")
	_require_read()
	invoices = {i.name: i for i in rental_invoices(start, end, company)}
	if not invoices:
		return []
	rows = frappe.get_all(
		"GL Entry",
		filters={"voucher_type": "Sales Invoice", "voucher_no": ["in", list(invoices)], "is_cancelled": 0},
		fields=["voucher_no", "posting_date", "account", "debit", "credit", "party", "remarks"],
		order_by="posting_date asc, voucher_no asc, creation asc",
		limit_page_length=MAX_ROWS + 1,
	)
	if len(rows) > MAX_ROWS:
		frappe.throw(_("Too many ledger lines; choose a shorter period"))
	for r in rows:
		r["currency"] = invoices[r.voucher_no].currency
	return rows


def _generic(rows):
	head = ["Date", "Voucher", "Account", "Debit", "Credit", "Party", "Currency", "Remarks"]
	body = [
		[
			str(r.posting_date),
			r.voucher_no,
			r.account,
			flt(r.debit, 2),
			flt(r.credit, 2),
			r.party or "",
			r.currency,
			r.remarks or "",
		]
		for r in rows
	]
	return head, body


def _xero(rows):
	head = [
		"*Narration",
		"*Date",
		"Description",
		"*AccountCode",
		"*TaxRate",
		"*Amount",
		"Tracking Name 1",
		"Tracking Option 1",
	]
	body = [
		[
			f"Rental invoice {r.voucher_no}",
			str(r.posting_date),
			r.party or r.account,
			r.account,
			"No tax",
			flt(flt(r.debit) - flt(r.credit), 2),  # Xero: debits positive, credits negative
			"",
			"",
		]
		for r in rows
	]
	return head, body


def _quickbooks(rows):
	head = ["Journal No", "Journal Date", "Account", "Debits", "Credits", "Description", "Name", "Currency"]
	body = [
		[
			r.voucher_no,
			str(r.posting_date),
			r.account,
			flt(r.debit, 2) or "",
			flt(r.credit, 2) or "",
			r.remarks or "",
			r.party or "",
			r.currency,
		]
		for r in rows
	]
	return head, body


def export_csv(from_date, to_date, fmt="generic", company=None) -> str:
	_check(from_date, to_date, fmt)
	rows = journal_lines(from_date, to_date, company)
	head, body = {"generic": _generic, "xero": _xero, "quickbooks": _quickbooks}[fmt](rows)
	buf = io.StringIO()
	writer = csv.writer(buf)
	writer.writerow(head)
	writer.writerows(body)
	return buf.getvalue()


def summary(from_date, to_date, company=None) -> dict:
	"""Counts and totals for the preview before downloading."""
	start, end = _check(from_date, to_date, "generic")
	rows = journal_lines(start, end, company)
	return {
		"from_date": str(start),
		"to_date": str(end),
		"invoices": len({r.voucher_no for r in rows}),
		"lines": len(rows),
		"debit": flt(sum(flt(r.debit) for r in rows), 2),
		"credit": flt(sum(flt(r.credit) for r in rows), 2),
		"formats": list(FORMATS),
	}


def default_period():
	today = getdate()
	return str(add_days(today, -30)), str(today)
