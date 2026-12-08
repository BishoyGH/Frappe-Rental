"""Cash drawer and counter payments (F061).

A cashier opens a session with a float, takes cash against a booking's invoice or deposit, records pay-ins and
pay-outs, and closes by counting the drawer. Expected cash is the float plus cash taken in minus pay-outs; the
variance (counted minus expected) is stored for the manager. One open session per cashier. Money posts through
the existing paths (a Payment Entry against the booking's invoice, a deposit Journal Entry), so books stay in one
place; pay-ins and pay-outs only move the drawer and post nothing.
"""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from frappe_rental.compat import erpnext as compat
from frappe_rental.services.core import deposits

DOCTYPE = "Rental Cash Session"
KINDS = ("Invoice payment", "Deposit", "Pay in", "Pay out")
OUT = ("Pay out",)


def _precision() -> int:
	return int(frappe.db.get_default("currency_precision") or 2)


def current(user: str | None = None):
	name = frappe.db.get_value(DOCTYPE, {"cashier": user or frappe.session.user, "status": "Open"})
	return frappe.get_doc(DOCTYPE, name) if name else None


def open_session(opening_float=0, company: str | None = None, cash_account: str | None = None) -> dict:
	if current():
		frappe.throw(_("You already have an open cash drawer"))
	opening_float = flt(opening_float)
	if opening_float < 0:
		frappe.throw(_("The opening float cannot be negative"))
	company = (
		company
		or frappe.defaults.get_user_default("Company")
		or frappe.db.get_single_value("Global Defaults", "default_company")
		or next(iter(frappe.get_all("Company", pluck="name", order_by="creation", limit=1)), None)
	)
	account = (
		cash_account
		or frappe.get_cached_value("Company", company, "default_cash_account")
		or frappe.db.get_value(
			"Account", {"company": company, "account_type": "Cash", "is_group": 0}, "name", order_by="name"
		)
	)
	if not account:
		frappe.throw(_("Set a default cash account for {0}").format(company))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"status": "Open",
			"cashier": frappe.session.user,
			"company": company,
			"cash_account": account,
			"opened_on": now_datetime(),
			"opening_float": opening_float,
			"expected_cash": opening_float,
		}
	).insert()
	return state(doc)


def expected(doc) -> float:
	total = flt(doc.opening_float)
	for row in doc.entries:
		total += -flt(row.amount) if row.kind in OUT else flt(row.amount)
	return flt(total, _precision())


def state(doc) -> dict:
	return {
		"name": doc.name,
		"status": doc.status,
		"opening_float": doc.opening_float,
		"expected_cash": expected(doc),
		"counted_cash": doc.counted_cash,
		"variance": doc.variance,
		"opened_on": doc.opened_on,
		"closed_on": doc.closed_on,
		"entries": [
			{k: row.get(k) for k in ("kind", "amount", "rental_booking", "reference", "note", "posted_on")}
			for row in doc.entries
		],
	}


def take(kind: str, amount, booking: str | None = None, note: str | None = None) -> dict:
	"""Record one drawer movement. Counter payments need a booking; pay-ins and pay-outs need a note."""
	if kind not in KINDS:
		frappe.throw(_("Choose a movement type"))
	amount = flt(amount, _precision())
	if amount <= 0:
		frappe.throw(_("The amount must be above zero"))
	doc = current()
	if not doc:
		frappe.throw(_("Open the cash drawer first"))
	reference = None
	if kind in ("Invoice payment", "Deposit"):
		reference = _post(doc, kind, amount, booking)
	elif not (note or "").strip():
		frappe.throw(_("Say what the money is for"))
	elif kind in OUT and amount > expected(doc):
		frappe.throw(_("The drawer holds only {0}").format(expected(doc)))
	doc.append(
		"entries",
		{
			"kind": kind,
			"amount": amount,
			"rental_booking": booking,
			"reference": reference,
			"note": (note or "")[:300] or None,
			"posted_on": now_datetime(),
		},
	)
	doc.expected_cash = expected(doc)
	doc.save()
	return state(doc)


def _post(doc, kind: str, amount: float, booking: str | None) -> str:
	if not booking or not frappe.db.exists("Rental Booking", booking):
		frappe.throw(_("Choose a booking"))
	if not frappe.has_permission("Rental Booking", "write", booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if kind == "Deposit":
		deposit = frappe.db.get_value("Rental Deposit", {"rental_booking": booking})
		if not deposit:
			frappe.throw(_("This booking has no deposit"))
		return deposits.collect(deposit, amount, cash_account=doc.cash_account, reference=doc.name)
	invoice = frappe.db.get_value("Rental Booking", booking, "sales_invoice")
	if not invoice:
		frappe.throw(_("This booking has no invoice yet"))
	outstanding = flt(frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount"))
	if amount > outstanding:
		frappe.throw(_("The invoice has only {0} outstanding").format(outstanding))
	return compat.make_invoice_payment(invoice, amount, doc.cash_account, doc.name)


def close(counted, note: str | None = None) -> dict:
	doc = current()
	if not doc:
		frappe.throw(_("There is no open cash drawer"))
	counted = flt(counted, _precision())
	if counted < 0:
		frappe.throw(_("The counted cash cannot be negative"))
	doc.expected_cash = expected(doc)
	doc.counted_cash = counted
	doc.variance = flt(counted - doc.expected_cash, _precision())
	doc.status = "Closed"
	doc.closed_on = now_datetime()
	doc.close_note = (note or "")[:300] or None
	doc.save()
	return state(doc)


def history(limit: int = 20) -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		fields=[
			"name",
			"cashier",
			"status",
			"opened_on",
			"closed_on",
			"expected_cash",
			"counted_cash",
			"variance",
		],
		order_by="opened_on desc",
		limit=min(int(limit), 100),
	)
