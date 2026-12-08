"""Add-on shop (F082): a customer buys extras after the booking is confirmed.

The extras are the optional charges on the item's rate card, the same ones offered at checkout. A purchase is
queued as a billable event, so it joins the booking's next invoice and is billed once. Buying the same extra
twice is allowed (two helmets); an idempotency key on the API call stops a double click from doing it by
accident. Staff see the purchases on the booking's billable events with the type "Other".
"""

import frappe
from frappe import _
from frappe.utils import cint, flt

from frappe_rental.services.billing import billable_events
from frappe_rental.services.core import checkout, public_site

BUYABLE = ("Confirmed", "Checked Out")
MAX_QTY = 20


def _check(doc) -> None:
	if doc.docstatus != 1 or doc.status not in BUYABLE:
		frappe.throw(_("Add-ons can be bought for a confirmed booking that has not been returned"))


def offered(name: str) -> dict:
	"""Extras the customer can still buy for their own booking, with the ones already bought."""
	doc = checkout.own_booking(name)
	with checkout._as_system():
		can = doc.docstatus == 1 and doc.status in BUYABLE
		items = checkout.extras(doc.lines[0].rental_item) if can and doc.lines else []
		bought = frappe.get_all(
			billable_events.DOCTYPE,
			filters={"rental_booking": name, "source_doctype": "Rental Charge"},
			fields=["name", "description", "amount", "status"],
			order_by="creation",
		)
	return {"can_buy": can, "extras": items, "bought": bought}


def buy(name: str, charge: str, qty: int = 1) -> dict:
	"""Queue one extra on my booking. Returns the new list of what I bought."""
	doc = checkout.own_booking(name)
	_check(doc)
	qty = cint(qty)
	if not 1 <= qty <= MAX_QTY:
		frappe.throw(_("Choose a quantity between 1 and {0}").format(MAX_QTY))
	with (
		checkout._as_system()
	):  # the customer's own booking (own_booking above); queuing a charge needs no desk role
		item = public_site._published(doc.lines[0].rental_item)
		row = checkout._extra_rows(item, [charge], doc)[0]
		amount = flt(row["amount"]) * qty
		if amount <= 0:
			frappe.throw(_("This add-on has no price"))
		label = row["description"] if qty == 1 else f"{row['description']} × {qty}"
		event = billable_events.add(name, "Other", amount, _("Add-on: {0}").format(label))
		frappe.db.set_value(
			billable_events.DOCTYPE, event, {"source_doctype": "Rental Charge", "source_name": charge}
		)
	return offered(name)
