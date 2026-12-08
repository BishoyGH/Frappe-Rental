"""Referral links with reward (F083).

Every customer has one referral code (a Rental Referral row with status Code). A new customer who signs up
with a friend's code gets a Pending row of their own; when their first rental is returned the referrer is
paid ``referral_reward`` as account credit (F043), once. Self-referral, a second referrer for the same
customer, and a friend who already rented are refused.
"""

import secrets

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

DOCTYPE = "Rental Referral"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def validate_referral(doc) -> None:
	if doc.status == "Code" and doc.referred_customer:
		frappe.throw(_("A referral code row cannot have a referred customer"))
	if doc.status != "Code" and not doc.referred_customer:
		frappe.throw(_("A referral needs the referred customer"))
	if doc.referred_customer and doc.referred_customer == doc.referrer:
		frappe.throw(_("You cannot refer yourself"))
	doc.code = (doc.code or "").strip().upper()


def reward_amount() -> float:
	return flt(frappe.db.get_single_value("Rental Settings", "referral_reward"))


def code_for(customer: str) -> str:
	"""The customer's referral code, created on first use."""
	existing = frappe.db.get_value(DOCTYPE, {"referrer": customer, "status": "Code"}, "code")
	if existing:
		return existing
	for _attempt in range(10):
		code = "".join(secrets.choice(ALPHABET) for _ in range(8))
		if not frappe.db.exists(DOCTYPE, {"code": code, "status": "Code"}):
			break
	doc = frappe.get_doc({"doctype": DOCTYPE, "referrer": customer, "code": code, "status": "Code"})
	doc.flags.ignore_permissions = True  # the API layer checked whose code this is; customers cannot write it
	doc.insert()
	return code


def apply(code: str, customer: str) -> str:
	"""Record that ``customer`` came from the owner of ``code``. Returns the referral row."""
	if not reward_amount():
		frappe.throw(_("Referrals are not turned on"))
	code = (code or "").strip().upper()
	referrer = frappe.db.get_value(DOCTYPE, {"code": code, "status": "Code"}, "referrer")
	if not referrer:
		frappe.throw(_("This referral code is not valid"))
	if referrer == customer:
		frappe.throw(_("You cannot refer yourself"))
	if frappe.db.exists(DOCTYPE, {"referred_customer": customer}):
		frappe.throw(_("This customer was already referred"))
	if frappe.db.exists("Rental Booking", {"customer": customer, "docstatus": ["<", 2]}):
		frappe.throw(_("Referral codes are for new customers only"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"referrer": referrer,
			"code": code,
			"status": "Pending",
			"referred_customer": customer,
		}
	)
	doc.flags.ignore_permissions = (
		True  # the API layer resolved the customer; customers cannot write referrals
	)
	doc.insert()
	return doc.name


def reward_for_booking(booking: str) -> float:
	"""Pay the referrer when the referred customer's first rental is returned. Once per referral."""
	from frappe_rental.services.core import credit

	customer = frappe.db.get_value("Rental Booking", booking, "customer")
	name = frappe.db.get_value(DOCTYPE, {"referred_customer": customer, "status": "Pending"})
	amount = reward_amount()
	if not name or not amount:
		return 0.0
	row = frappe.get_doc(DOCTYPE, name)
	credit.add_once(row.referrer, amount, "Referral", row, _("Referral reward for {0}").format(customer))
	row.db_set({"status": "Rewarded", "reward": amount, "rewarded_on": now_datetime(), "booking": booking})
	return amount


def on_event(event: str, log) -> None:
	if event != "returned":
		return
	booking = frappe.db.get_value("Rental Handover", log.reference_name, "rental_booking")
	if booking:
		reward_for_booking(booking)


def summary(customer: str) -> dict:
	rows = frappe.get_all(
		DOCTYPE,
		filters={"referrer": customer, "status": ["!=", "Code"]},
		fields=["referred_customer", "status", "reward"],
	)
	return {
		"code": code_for(customer),
		"reward": reward_amount(),
		"referred": rows,
		"earned": flt(sum(flt(r.reward) for r in rows if r.status == "Rewarded"), 2),
	}
