"""Message thread between a customer and staff, per booking (F080).

The customer writes from My bookings, staff from the booking in the staff app. A customer message raises
``booking_message_received`` (in-app alert for staff, Notifications, webhooks); a staff message queues nothing
else yet. Messages are plain text up to 1000 characters, 100 per booking, and are never edited or deleted.
Reading a thread marks the other side's messages read.
"""

import frappe
from frappe import _

from frappe_rental.services import checkout, events

DOCTYPE = "Rental Booking Message"
MAX_LENGTH = 1000
MAX_PER_BOOKING = 100


def _clean(body: str) -> str:
	body = (body or "").strip()
	if not body:
		frappe.throw(_("Write a message"))
	return body[:MAX_LENGTH]


def _add(booking, sender_type: str, body: str):
	if frappe.db.count(DOCTYPE, {"rental_booking": booking.name}) >= MAX_PER_BOOKING:
		frappe.throw(_("This conversation is full. Please call us."))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_booking": booking.name,
			"customer": booking.customer,
			"sender_type": sender_type,
			"sender": frappe.session.user,
			"body": _clean(body),
		}
	)
	doc.flags.ignore_permissions = True  # callers checked ownership or staff permission
	doc.insert()
	return doc


def _rows(booking_name: str, other_side: str) -> list[dict]:
	rows = frappe.get_all(
		DOCTYPE,
		filters={"rental_booking": booking_name},
		fields=["name", "sender_type", "body", "creation", "read_by_other"],
		order_by="creation asc",
		limit=MAX_PER_BOOKING,
	)
	unread = [r["name"] for r in rows if r["sender_type"] == other_side and not r["read_by_other"]]
	for name in unread:
		frappe.db.set_value(DOCTYPE, name, "read_by_other", 1, update_modified=False)
	return rows


def customer_send(booking_name: str, body: str) -> dict:
	booking = checkout.own_booking(booking_name)
	with checkout._as_system():
		doc = _add(booking, "Customer", body)
		events.emit("booking_message_received", doc)
	return {"name": doc.name}


def customer_thread(booking_name: str) -> list[dict]:
	booking = checkout.own_booking(booking_name)
	return _rows(booking.name, "Staff")


def staff_send(booking_name: str, body: str) -> dict:
	if not frappe.has_permission("Rental Booking", "read", booking_name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe_rental.services import inbound_email

	booking = frappe.get_doc("Rental Booking", booking_name)
	doc = _add(booking, "Staff", body)
	return {"name": doc.name, "emailed": inbound_email.notify_customer(booking_name, doc.body)}


def staff_thread(booking_name: str) -> list[dict]:
	if not frappe.has_permission("Rental Booking", "read", booking_name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return _rows(booking_name, "Customer")


def unread_for_staff() -> int:
	return frappe.db.count(DOCTYPE, {"sender_type": "Customer", "read_by_other": 0})
