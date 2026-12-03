"""Gift cards and vouchers (F028).

Staff issue a card (or the shop does once a gateway is wired) with an amount and an optional expiry. The holder
redeems the code once: the full value moves to their credit balance (F043), which is then used on bookings.
Selling cards on the website needs a payment provider and is not part of this module.
"""

import secrets

import frappe
from frappe import _
from frappe.utils import flt, getdate, now_datetime, today

DOCTYPE = "Rental Gift Card"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I


def _new_code() -> str:
	return "-".join("".join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(3))


def ensure_code(doc) -> None:
	"""The code is the document name, so it must exist before naming."""
	doc.code = (doc.code or _new_code()).strip().upper()


def validate_gift_card(doc) -> None:
	if flt(doc.amount) <= 0:
		frappe.throw(_("The gift card amount must be greater than zero"))
	if doc.expires_on and getdate(doc.expires_on) < getdate(today()) and doc.is_new():
		frappe.throw(_("The expiry date is in the past"))


def issue(amount: float, purchaser=None, recipient_email=None, expires_on=None, message=None) -> str:
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"amount": amount,
			"purchaser": purchaser,
			"recipient_email": recipient_email,
			"expires_on": expires_on,
			"message": message,
		}
	)
	doc.insert()
	return doc.code


def redeem(code: str, customer: str) -> dict:
	"""Move the card's value to the customer's credit. A card can be redeemed once."""
	from frappe_rental.services import credit

	code = (code or "").strip().upper()
	name = frappe.db.get_value(DOCTYPE, {"code": code})
	if not name:
		frappe.throw(_("This gift card code is not valid"))
	frappe.db.get_value(DOCTYPE, name, "status", for_update=True)  # one redeemer at a time
	card = frappe.get_doc(DOCTYPE, name)
	if card.status == "Redeemed":
		frappe.throw(_("This gift card has already been used"))
	if card.status != "Active":
		frappe.throw(_("This gift card is not valid"))
	if card.expires_on and getdate(card.expires_on) < getdate(today()):
		card.db_set("status", "Expired")
		frappe.throw(_("This gift card has expired"))
	credit.add(customer, flt(card.amount), "Gift Card", card, _("Gift card {0}").format(card.code))
	card.db_set({"status": "Redeemed", "redeemed_by": customer, "redeemed_on": now_datetime()})
	return {"amount": flt(card.amount), "balance": credit.balance(customer)}


def cancel(code: str) -> None:
	name = frappe.db.get_value(DOCTYPE, {"code": (code or "").strip().upper()})
	if not name:
		frappe.throw(_("This gift card code is not valid"))
	if frappe.db.get_value(DOCTYPE, name, "status") != "Active":
		frappe.throw(_("Only an active gift card can be cancelled"))
	frappe.db.set_value(DOCTYPE, name, "status", "Cancelled")


def expire() -> int:
	"""Daily: mark unredeemed cards past their expiry."""
	names = frappe.get_all(DOCTYPE, filters={"status": "Active", "expires_on": ["<", today()]}, pluck="name")
	for name in names:
		frappe.db.set_value(DOCTYPE, name, "status", "Expired")
	return len(names)
