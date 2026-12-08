"""Early check-in and late check-out requests (F005).

A signed-in customer asks, on a Confirmed or Checked Out booking, to arrive earlier than the booking start (Early
check-in) or leave later than its end (Late check-out). Staff approve with an optional fee or decline with a note.
An approved fee is queued as a billable event, so it lands on the booking's next invoice once (the request is the
event source). The booking's own dates and availability are not changed: this is a courtesy window for the
guest, and staff see it on the request. One pending request per kind per booking; a decision is final.
"""

import frappe
from frappe import _
from frappe.utils import flt, get_datetime

from frappe_rental.services.billing import billable_events
from frappe_rental.services.core import checkout
from frappe_rental.services.operations import events

DOCTYPE = "Rental Time Request"
KINDS = ("Early check-in", "Late check-out")
REQUESTABLE = ("Confirmed", "Checked Out")
MAX_SHIFT_HOURS = 24


def make(booking_name: str, kind: str, requested_time, note: str | None = None) -> dict:
	booking = checkout.own_booking(booking_name)
	if booking.docstatus != 1 or booking.status not in REQUESTABLE:
		frappe.throw(_("Time requests can only be made on a confirmed or active booking"))
	if kind not in KINDS:
		frappe.throw(_("Choose early check-in or late check-out"))
	when = get_datetime(requested_time)
	start, end = get_datetime(booking.from_datetime), get_datetime(booking.to_datetime)
	if kind == "Early check-in":
		hours = (start - when).total_seconds() / 3600
	else:
		hours = (when - end).total_seconds() / 3600
	if hours <= 0:
		frappe.throw(
			_("Pick a time before the booking starts")
			if kind == KINDS[0]
			else _("Pick a time after the booking ends")
		)
	if hours > MAX_SHIFT_HOURS:
		frappe.throw(_("A request can move the time by {0} hours at most").format(MAX_SHIFT_HOURS))
	if frappe.db.exists(DOCTYPE, {"rental_booking": booking.name, "kind": kind, "status": "Pending"}):
		frappe.throw(_("You already have a pending {0} request").format(_(kind).lower()))
	with checkout._as_system():  # the booking is the session user's own (own_booking above)
		doc = frappe.get_doc(
			{
				"doctype": DOCTYPE,
				"rental_booking": booking.name,
				"customer": booking.customer,
				"kind": kind,
				"requested_time": when,
				"requested_by": frappe.session.user,
				"note": (note or "")[:300] or None,
			}
		).insert()
		events.emit("time_request_made", doc)
	return {"name": doc.name, "status": "Pending"}


def decide(name: str, approve: bool, fee=0, note: str | None = None) -> dict:
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status != "Pending":
		frappe.throw(_("This request was already {0}").format(_(doc.status)))
	fee = flt(fee)
	if fee < 0:
		frappe.throw(_("The fee cannot be negative"))
	if not approve and not (note or "").strip():
		frappe.throw(_("Say why the request is declined"))
	doc.status = "Approved" if approve else "Declined"
	doc.fee = fee if approve else 0
	doc.decision_note = note
	doc.save()
	if approve and fee > 0:
		billable_events.add(doc.rental_booking, "Other", fee, _("{0} fee").format(_(doc.kind)), source=doc)
	events.emit("time_request_decided", doc)
	return {"name": doc.name, "status": doc.status, "fee": doc.fee}


def mine(booking_name: str) -> list[dict]:
	booking = checkout.own_booking(booking_name)
	return frappe.get_all(
		DOCTYPE,
		filters={"rental_booking": booking.name},
		fields=["name", "kind", "requested_time", "status", "fee", "decision_note", "creation"],
		order_by="creation desc",
	)


def listing(status: str = "Pending") -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		filters={"status": status},
		fields=[
			"name",
			"rental_booking",
			"customer",
			"kind",
			"requested_time",
			"note",
			"status",
			"fee",
			"creation",
		],
		order_by="creation asc",
		limit=200,
	)
