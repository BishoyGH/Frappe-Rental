"""Write-off wizard for small balances (F052).

``candidates`` lists open rental invoices whose balance is at most the limit (Rental Settings, or a smaller
one passed in). ``write_off`` clears each balance with a Journal Entry that debits the write-off expense account
and credits the receivable against the invoice, so ERPNext shows the invoice as paid and the books balance.
An invoice already cleared is skipped, so running the wizard twice never writes off twice. A larger balance is cleared only
with a covering approved Write-off request for that invoice (F175), which is then used up; otherwise raise a
credit note. Only invoices linked to a booking directly are listed.
"""

import frappe
from frappe import _
from frappe.utils import flt

from frappe_rental.compat import erpnext as compat
from frappe_rental.services import approvals

ROLES = ("Rental Admin", "Rental Manager", "Rental Accountant", "System Manager")


def check_permission() -> None:
	if not set(ROLES) & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def limit(max_amount=None) -> float:
	setting = flt(frappe.db.get_single_value("Rental Settings", "write_off_limit"))
	return min(flt(max_amount), setting) if max_amount not in (None, "") else setting


def approved_invoices() -> list[str]:
	"""Invoices the current user holds an approved, unused Write-off request for."""
	return frappe.get_all(
		approvals.DOCTYPE,
		filters={
			"kind": "Write-off",
			"status": "Approved",
			"reference_doctype": "Sales Invoice",
			"requested_by": frappe.session.user,
		},
		pluck="reference_name",
	)


def candidates(max_amount=None, customer: str | None = None) -> list[dict]:
	check_permission()
	top = limit(max_amount)
	if top <= 0:
		return []
	extra = approved_invoices()
	filters = [
		["docstatus", "=", 1],
		["is_return", "=", 0],
		["rental_booking", "is", "set"],
		["outstanding_amount", ">", 0],
	]
	if customer:
		filters.append(["customer", "=", customer])
	fields = ["name", "customer", "posting_date", "currency", "grand_total", "outstanding_amount"]
	order = "posting_date asc, name asc"
	rows = frappe.get_all(
		"Sales Invoice",
		filters=[*filters, ["outstanding_amount", "<=", top]],
		fields=fields,
		order_by=order,
		limit=500,
	)
	if extra:
		over = frappe.get_all(
			"Sales Invoice",
			filters=[*filters, ["outstanding_amount", ">", top], ["name", "in", extra]],
			fields=fields,
			order_by=order,
		)
		rows += [
			r
			for r in over
			if approvals.is_approved("Write-off", r.outstanding_amount, "Sales Invoice", r.name)
		]
	return rows


def write_off(invoices: list[str], max_amount=None) -> dict:
	check_permission()
	account = frappe.db.get_single_value("Rental Settings", "write_off_account")
	if not account:
		frappe.throw(_("Set the write-off account in Rental Settings"))
	top = limit(max_amount)
	done, skipped = [], []
	for name in dict.fromkeys(invoices or []):
		frappe.db.sql("select name from `tabSales Invoice` where name=%s for update", name)
		si = frappe.db.get_value(
			"Sales Invoice",
			name,
			["docstatus", "is_return", "outstanding_amount", "rental_booking"],
			as_dict=True,
		)
		amount = flt(si.outstanding_amount) if si else 0
		cover = None
		if si and amount > top:
			cover = approvals.is_approved("Write-off", amount, "Sales Invoice", name)
		if (
			not si
			or si.docstatus != 1
			or si.is_return
			or not si.rental_booking
			or amount <= 0
			or (amount > top and not cover)
		):
			skipped.append(name)
			continue
		if cover:
			approvals.consume(cover)
		done.append(
			{
				"invoice": name,
				"amount": amount,
				"journal_entry": compat.make_write_off_entry(name, amount, account),
			}
		)
	return {"written_off": done, "skipped": skipped, "total": flt(sum(d["amount"] for d in done))}
