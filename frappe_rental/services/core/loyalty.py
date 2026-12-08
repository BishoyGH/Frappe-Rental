"""Loyalty points (F027): earn on spend, redeem as account credit.

Points are a ledger of Rental Loyalty Entry rows. A booking earns points once, when its rental is returned,
at ``loyalty_points_per_unit`` per unit of the booking total. Redeeming turns points into credit (F043) at
``loyalty_point_value`` per point, in one transaction with the matching negative points row.
"""

import math

import frappe
from frappe import _
from frappe.utils import cint, flt

DOCTYPE = "Rental Loyalty Entry"
KINDS = ("Earned", "Redeemed", "Adjusted", "Expired")


def settings() -> frappe._dict:
	return frappe._dict(
		enabled=cint(frappe.db.get_single_value("Rental Settings", "loyalty_enabled")),
		per_unit=flt(frappe.db.get_single_value("Rental Settings", "loyalty_points_per_unit")),
		value=flt(frappe.db.get_single_value("Rental Settings", "loyalty_point_value")),
	)


def validate_loyalty_entry(doc) -> None:
	if doc.kind not in KINDS:
		frappe.throw(_("Unknown points type"))
	if not cint(doc.points):
		frappe.throw(_("Points cannot be zero"))
	if not doc.is_new():
		frappe.throw(_("Points entries cannot be changed; add a new entry instead"))
	if cint(doc.points) < 0 and balance(doc.customer) + cint(doc.points) < 0:
		frappe.throw(_("Not enough points: balance is {0}").format(balance(doc.customer)))


def balance(customer: str) -> int:
	row = frappe.db.sql("select sum(points) from `tabRental Loyalty Entry` where customer = %s", customer)
	return cint(row[0][0] if row else 0)


def add(customer: str, points: int, kind: str = "Adjusted", booking=None, note=None) -> str:
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"customer": customer,
			"points": cint(points),
			"kind": kind,
			"booking": booking,
			"note": note,
		}
	)
	doc.flags.ignore_permissions = (
		True  # callers (the API layer) check who may do this; customers cannot write ledgers
	)
	doc.insert()
	return doc.name


def points_for(total: float) -> int:
	cfg = settings()
	return max(0, math.floor(flt(total) * cfg.per_unit))


def earn_for_booking(booking: str) -> int:
	"""Award points for a returned booking, once. Returns the points awarded (0 when off or already done)."""
	cfg = settings()
	if not cfg.enabled or frappe.db.exists(DOCTYPE, {"booking": booking, "kind": "Earned"}):
		return 0
	customer, total = frappe.db.get_value("Rental Booking", booking, ["customer", "grand_total"])
	points = points_for(total)
	if points:
		add(customer, points, "Earned", booking, _("Rental {0}").format(booking))
	return points


def redeem(customer: str, points: int) -> dict:
	"""Turn points into credit. The points row and the credit row are written together."""
	from frappe_rental.services.core import credit

	cfg = settings()
	points = cint(points)
	if not cfg.enabled:
		frappe.throw(_("Loyalty points are not turned on"))
	if points <= 0:
		frappe.throw(_("Points must be greater than zero"))
	amount = flt(points * cfg.value, 2)
	if amount <= 0:
		frappe.throw(_("The point value is not set in Rental Settings"))
	add(customer, -points, "Redeemed", note=_("Redeemed for credit"))  # raises when short
	credit.add(customer, amount, "Loyalty", note=_("{0} points").format(points))
	return {"points": balance(customer), "credit": credit.balance(customer), "added": amount}


def on_event(event: str, log) -> None:
	"""Rental event handler: a returned rental earns points (``rental_event_handlers`` hook)."""
	if event != "returned":
		return
	booking = frappe.db.get_value("Rental Handover", log.reference_name, "rental_booking")
	if booking:
		earn_for_booking(booking)
