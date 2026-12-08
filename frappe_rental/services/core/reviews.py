"""Reviews and ratings after return (F072), moderated, shown on item pages.

A customer can review a booking once, after it is returned. A review starts Pending; only Approved reviews
count towards an item's rating and appear on its page, with the reviewer shown by first name and initial.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt

DOCTYPE = "Rental Review"
REVIEWABLE = ("Returned", "Closed")


def validate_review(doc) -> None:
	if not 1 <= cint(doc.rating) <= 5:
		frappe.throw(_("The rating must be from 1 to 5"))
	booking = frappe.db.get_value(
		"Rental Booking", doc.booking, ["status", "customer", "docstatus"], as_dict=True
	)
	if not booking:
		frappe.throw(_("Booking not found"), frappe.DoesNotExistError)
	if doc.is_new():
		if booking.status not in REVIEWABLE:
			frappe.throw(_("You can review a rental after it has been returned"))
		doc.status = "Pending"
	doc.customer = booking.customer
	doc.rental_item = frappe.db.get_value(
		"Rental Booking Line", {"parent": doc.booking}, "rental_item", order_by="idx"
	)
	doc.title = (doc.title or "").strip()[:140]


def submit(booking: str, rating: int, comment: str | None = None, title: str | None = None) -> str:
	"""A customer reviews their own returned booking."""
	from frappe_rental.services.core import checkout

	checkout.own_booking(booking)  # not found for anyone else's booking
	doc = frappe.get_doc(
		{"doctype": DOCTYPE, "booking": booking, "rating": cint(rating), "comment": comment, "title": title}
	)
	doc.flags.ignore_permissions = True  # the booking ownership check above is the permission
	try:
		doc.insert()
	except frappe.UniqueValidationError:
		frappe.throw(_("You have already reviewed this booking"))
	return doc.name


def moderate(name: str, approve: bool, reply: str | None = None) -> dict:
	doc = frappe.get_doc(DOCTYPE, name)
	doc.check_permission("write")
	doc.status = "Approved" if approve else "Rejected"
	if reply is not None:
		doc.reply = reply
	doc.save()
	return {"name": name, "status": doc.status}


def _public_name(customer: str) -> str:
	full = (frappe.db.get_value("Customer", customer, "customer_name") or "").split()
	if not full:
		return _("Guest")
	return full[0] if len(full) == 1 else f"{full[0]} {full[-1][0]}."


def summary(item: str, limit: int = 10) -> dict:
	"""Average rating and the newest approved reviews of an item. Safe for the public page."""
	rows = frappe.get_all(
		DOCTYPE,
		filters={"rental_item": item, "status": "Approved"},
		fields=["customer", "rating", "title", "comment", "reply", "creation"],
		order_by="creation desc",
	)
	count = len(rows)
	average = flt(sum(r.rating for r in rows) / count, 1) if count else 0
	return {
		"average": average,
		"count": count,
		"reviews": [
			{
				"name": _public_name(r.customer),
				"rating": r.rating,
				"title": r.title,
				"comment": r.comment,
				"reply": r.reply,
				"date": r.creation,
			}
			for r in rows[: max(cint(limit), 0)]
		],
	}
