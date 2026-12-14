"""Invoicing a Rental Order through the native Sales Invoice (R043, R044, R045).

A daily job (`run_due`) first extends open-ended orders, then turns every Planned schedule row that is due,
plus the approved Billable Events, into one Sales Invoice per order.

- Idempotent: the order is row-locked, and the invoice stores a key made of the order and the rows it bills
  (`rental_billing_key`). A rerun, or a second worker, finds the rows Invoiced or the existing invoice and
  makes nothing.
- Payment Schedule: when the order has a Payment Terms Template the invoice carries it, so ERPNext builds the
  instalment rows and due dates itself.
- A payment against an invoice flows back to the order through `on_payment_entry`, which marks rows Paid.
"""

import hashlib

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from frappe_rental.compat import erpnext as compat
from frappe_rental.services._common import lock_doc
from frappe_rental.services.billing import billable_events
from frappe_rental.services.operations import events
from frappe_rental.services.orders import items

ROW = "Rental Order Schedule"
BILLED = ("Confirmed", "Active")


def run_due(today=None) -> list[str]:
	"""Scheduler (daily): extend open-ended orders, then invoice what is due. Returns the invoice names."""
	today = getdate(today or nowdate())
	extend_open_ended(today)
	names = _orders_to_invoice(today)
	made = []
	for name in names:
		frappe.db.savepoint("rental_invoice_order")
		try:
			invoice = invoice_due(name, today)
		except Exception:
			frappe.db.rollback(save_point="rental_invoice_order")  # one bad order never undoes the others
			frappe.log_error(title=_("Rental invoicing failed for {0}").format(name))
			continue
		if invoice:
			made.append(invoice)
	return made


def _orders_to_invoice(today) -> list[str]:
	rows = frappe.db.sql(
		f"""select distinct o.name from `tabRental Order` o
		join `tab{ROW}` r on r.parent = o.name and r.parenttype = 'Rental Order'
		where o.status in ('Confirmed', 'Active') and r.status = 'Planned' and r.invoice_date <= %s""",
		today,
	)
	events_due = frappe.db.sql(
		"""select distinct o.name from `tabRental Order` o
		join `tabRental Billable Event` e on e.rental_order = o.name
		where o.status in ('Confirmed', 'Active') and e.status = 'Pending' and e.approved = 1
		and e.event_date <= %s""",
		today,
	)
	return sorted({r[0] for r in rows} | {r[0] for r in events_due})


def extend_open_ended(today=None) -> list[str]:
	"""Plan the next period of every open-ended order. Safe to run any number of times."""
	today = getdate(today or nowdate())
	done = []
	for name in frappe.get_all(
		"Rental Order",
		filters={"status": ["in", list(BILLED)], "end_datetime": ["is", "not set"]},
		pluck="name",
	):
		doc = lock_doc("Rental Order", name)
		before = len(doc.schedule)
		doc.flags.today = today
		doc.flags.ignore_permissions = True  # system job, no user session
		doc.save()
		if len(doc.schedule) != before:
			done.append(name)
	return done


def invoice_due(name: str, today=None) -> str | None:
	"""Invoice the due rows and approved events of one order. None when nothing is due."""
	today = getdate(today or nowdate())
	doc = lock_doc("Rental Order", name)
	if doc.status not in BILLED:
		return None
	rows = [r for r in doc.schedule if r.status == "Planned" and getdate(r.invoice_date) <= today]
	pending = billable_events.pending(name, today)
	if not rows and not pending:
		return None
	key = (
		f"{name}:"
		+ hashlib.sha1(",".join(sorted([r.name for r in rows] + pending)).encode()).hexdigest()[:20]
	)
	existing = frappe.db.get_value("Sales Invoice", {"rental_billing_key": key, "docstatus": ["<", 2]})
	if existing:
		_mark(rows, existing)
		billable_events.mark_invoiced(pending, existing)
		return existing
	si = _build(doc, rows, pending, today, key)
	si.flags.ignore_permissions = True  # a mirror of a permitted order, made by the schedule
	si.insert()
	si.submit()
	_mark(rows, si.name)
	billable_events.mark_invoiced(pending, si.name)
	refresh(name)
	events.emit("invoice_created", si, extra={"rental_order": name})
	return si.name


def _build(doc, rows, pending, today, key):
	si = frappe.new_doc("Sales Invoice")
	si.update(
		{
			"customer": doc.customer,
			"company": doc.company,
			"currency": doc.currency,
			"posting_date": today,
			"set_posting_time": 1,
			"cost_center": doc.cost_center,
			"rental_order": doc.name,
			"rental_billing_key": key,
			"ignore_pricing_rule": 1,
			"update_stock": 0,
		}
	)
	if doc.price_list:
		si.selling_price_list = doc.price_list
	lines = {line.row_key: line for line in doc.lines}
	account = items.income_account(doc)
	for row in rows:
		line = lines.get(row.line)
		item = {
			"item_code": items.item_code(doc, line) if line else items.service_item(_("Rental")),
			"description": row.description,
			"qty": 1,
			"rate": flt(row.amount),
			"rental_unit": line.rental_unit if line else None,
			"rental_order": doc.name,
			"rental_order_line": row.line,
		}
		if account:
			item["income_account"] = account
		if doc.cost_center:
			item["cost_center"] = doc.cost_center
		si.append("items", item)
	billable_events.append_to_invoice(si, doc, pending)
	if doc.taxes_and_charges:
		si.taxes_and_charges = doc.taxes_and_charges
		for tax in compat.template_taxes(doc.taxes_and_charges):
			si.append("taxes", tax)
	if doc.payment_terms_template:
		si.payment_terms_template = doc.payment_terms_template
	else:
		si.due_date = today
	return si


def _mark(rows, invoice: str) -> None:
	for row in rows:
		frappe.db.set_value(ROW, row.name, {"status": "Invoiced", "sales_invoice": invoice})


def refresh(name: str) -> None:
	"""Bring the schedule rows and the order's invoiced and paid totals in line with their invoices."""
	doc = frappe.get_doc("Rental Order", name)
	invoiced = paid = 0.0
	for row in doc.schedule:
		if not row.sales_invoice:
			continue
		si = frappe.db.get_value(
			"Sales Invoice", row.sales_invoice, ["docstatus", "outstanding_amount"], as_dict=True
		)
		if not si or si.docstatus == 2:
			frappe.db.set_value(ROW, row.name, {"status": "Planned", "sales_invoice": None})
		elif row.status != "Credited":
			state = "Paid" if flt(si.outstanding_amount) <= 0 else "Invoiced"
			if state != row.status:
				frappe.db.set_value(ROW, row.name, "status", state)
	for si in frappe.get_all(
		"Sales Invoice",
		filters={"rental_order": name, "docstatus": 1},
		fields=["grand_total", "rounded_total", "outstanding_amount"],
	):
		total = flt(si.rounded_total or si.grand_total)
		invoiced += total
		paid += total - flt(si.outstanding_amount)
	frappe.db.set_value(
		"Rental Order", name, {"invoiced_amount": invoiced, "paid_amount": paid}, update_modified=False
	)


def on_payment_entry(doc, method=None) -> None:
	"""Payment Entry submitted or cancelled: refresh the orders of the invoices it settles."""
	orders = set()
	for ref in doc.get("references") or []:
		if ref.reference_doctype == "Sales Invoice":
			order = frappe.db.get_value("Sales Invoice", ref.reference_name, "rental_order")
			if order:
				orders.add(order)
	for name in orders:
		refresh(name)


def on_invoice_cancel(doc, method=None) -> None:
	if doc.get("rental_order"):
		refresh(doc.rental_order)
