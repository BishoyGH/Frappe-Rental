"""Billable events (R044): extra charges that join the order's next invoice.

Late fees, damage, delivery, extensions, termination fees and extra use (over the included meter units)
are queued as Rental Billable Event rows. The invoicing job adds every approved Pending event to the next
invoice of the order, or bills them on their own when no schedule row is due. A charge that needs a manager's
approval is queued with approved off and waits until it is ticked. Each
event is billed once: it is locked, then marked Invoiced with the invoice link in the same transaction.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

DOCTYPE = "Rental Billable Event"
ACCOUNT_SETTING = {
	"Overage": "rental_income_account",
	"Timesheet": "rental_income_account",
	"Late fee": "late_fee_income_account",
	"Damage": "damage_recovery_account",
	"Termination fee": "rental_income_account",
	"Delivery": "rental_income_account",
	"Extension": "rental_income_account",
	"Parts": "rental_income_account",
	"Other": "rental_income_account",
}


def validate(doc) -> None:
	if flt(doc.amount) <= 0:
		frappe.throw(_("Amount must be more than zero"))
	if doc.status == "Invoiced" and not doc.sales_invoice:
		frappe.throw(_("An invoiced event needs its Sales Invoice"))
	if not doc.rental_order:
		frappe.throw(_("A billable event needs an order"))
	if doc.is_new() and frappe.db.get_value("Rental Order", doc.rental_order, "status") == "Cancelled":
		frappe.throw(_("Order {0} is cancelled").format(doc.rental_order))


def add(
	order: str,
	event_type: str,
	amount,
	description=None,
	source=None,
	event_date=None,
	**extra,
) -> str:
	"""Queue a charge. With `source` (a document), the same source never queues twice."""
	if source is not None:
		existing = frappe.db.get_value(
			DOCTYPE,
			{"source_doctype": source.doctype, "source_name": source.name, "event_type": event_type},
		)
		if existing:
			return existing
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_order": order,
			"event_type": event_type,
			"amount": flt(amount),
			"description": description or _(event_type),
			"event_date": event_date or nowdate(),
			"source_doctype": source.doctype if source is not None else None,
			"source_name": source.name if source is not None else None,
			**extra,
		}
	)
	doc.flags.ignore_permissions = True  # queued by a permitted operation (return, damage, change)
	doc.insert()
	return doc.name


def pending(order: str, upto=None) -> list[str]:
	"""Approved Pending events of `order`, locked for this transaction."""
	upto = getdate(upto or nowdate())
	return [
		r[0]
		for r in frappe.db.sql(
			f"select name from `tab{DOCTYPE}` where rental_order=%s and status='Pending' and approved=1"
			" and event_date<=%s order by event_date, creation for update",
			(order, upto),
		)
	]


def income_account(event, company: str) -> str | None:
	account = event.income_account or frappe.db.get_single_value(
		"Rental Settings", ACCOUNT_SETTING.get(event.event_type, "rental_income_account")
	)
	if account and frappe.db.get_value("Account", account, "company") == company:
		return account
	return None


def append_to_invoice(si, order, names: list[str]) -> list[str]:
	"""Add events as invoice items. Returns the names added; mark them with `mark_invoiced` after insert."""
	added = []
	for name in names:
		event = frappe.get_doc(DOCTYPE, name)
		row = {
			"item_code": _mapped_item(event) or _event_item(event.event_type),
			"description": event.description or event.event_type,
			"qty": 1,
			"rate": flt(event.amount),
		}
		if event.get("rental_unit"):
			row["rental_unit"] = event.rental_unit
		account = income_account(event, order.company)
		if account:
			row["income_account"] = account
		if order.cost_center:
			row["cost_center"] = order.cost_center
		si.append("items", row)
		added.append(name)
	return added


def mark_invoiced(names: list[str], sales_invoice: str) -> None:
	for name in names:
		frappe.db.set_value(DOCTYPE, name, {"status": "Invoiced", "sales_invoice": sales_invoice})


def _mapped_item(event) -> str | None:
	"""Over-use lines use the Overage Item of the order's Rental Type."""
	if event.event_type != "Overage":
		return None
	rental_type = frappe.db.get_value("Rental Order", event.rental_order, "rental_type")
	return frappe.db.get_value("Rental Type", rental_type, "overage_item")


def _event_item(event_type: str) -> str:
	"""A non-stock service Item per event type, created the first time ("Rental Late fee")."""
	from frappe_rental.services.orders import items

	return items.service_item(f"Rental {event_type}")
