"""Portal: report an issue during the rental, with a photo (F086), on the native ERPNext Issue (A011).

Issue gets two custom fields (Rental Booking, Rental Unit) and one for the photo URL; the description, status,
resolution and customer are Issue's own. ``open_issue`` is the one way we create an Issue (the cleaning module uses
it for complaints too).

A signed-in customer reports a problem on a booking that is Confirmed or Checked Out. The photo (JPG, PNG or
PDF up to 5 MB, optional) is a private File. Reporting raises the `issue_reported` event, so staff get an
in-app alert. Staff mark the issue Resolved with a note. A booking can hold 10 open issues at most.
"""

import frappe
from frappe import _

from frappe_rental.services.core import checkout, self_checkin
from frappe_rental.services.operations import events

DOCTYPE = "Issue"
OPEN = ("Open", "Replied", "On Hold")
DONE = ("Resolved", "Closed")
REPORTABLE = ("Confirmed", "Checked Out")
MAX_OPEN = 10


def open_issue(subject: str, description: str, customer: str | None = None, **fields):
	"""Create a native Issue. The caller has already checked who may raise it."""
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"subject": (subject or description)[:140],
			"description": description[:1000],
			"customer": customer,
			**fields,
		}
	)
	doc.flags.ignore_permissions = True  # opened by a permission-checked action (portal report or rating)
	doc.insert()
	return doc


def report(booking_name: str, description: str, photo: str | None = None) -> dict:
	booking = checkout.own_booking(booking_name)
	if booking.docstatus != 1 or booking.status not in REPORTABLE:
		frappe.throw(_("Issues can only be reported on a confirmed or active booking"))
	description = (description or "").strip()
	if len(description) < 5:
		frappe.throw(_("Describe the problem"))
	if frappe.db.count(DOCTYPE, {"rental_booking": booking.name, "status": ["in", OPEN]}) >= MAX_OPEN:
		frappe.throw(_("This booking already has {0} open issues").format(MAX_OPEN))
	decoded = self_checkin._decode(photo) if photo else None
	with checkout._as_system():  # the booking is the session user's own (own_booking above)
		doc = open_issue(
			description,
			description,
			booking.customer,
			rental_booking=booking.name,
			rental_unit=next((ln.rental_unit for ln in booking.lines if ln.rental_unit), None),
			raised_by=frappe.session.user,
			via_customer_portal=1,
		)
		if decoded:
			content, ext = decoded
			file = frappe.get_doc(
				{
					"doctype": "File",
					"file_name": f"{doc.name}.{ext}",
					"attached_to_doctype": DOCTYPE,
					"attached_to_name": doc.name,
					"is_private": 1,
					"content": content,
				}
			).insert()
			doc.db_set("rental_photo", file.file_url)
		events.emit("issue_reported", doc)
	return {"name": doc.name, "status": "Open"}


def mine(booking_name: str) -> list[dict]:
	booking = checkout.own_booking(booking_name)
	return frappe.get_all(
		DOCTYPE,
		filters={"rental_booking": booking.name},
		fields=["name", "description", "status", "resolution_details as resolution", "creation"],
		order_by="creation desc",
	)


def listing(status: str = "Open") -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		filters={"status": ["in", OPEN if status == "Open" else DONE]},
		fields=[
			"name",
			"rental_booking",
			"customer",
			"rental_unit",
			"description",
			"status",
			"rental_photo as photo",
			"creation",
		],
		order_by="creation asc",
		limit=200,
	)


def resolve(name: str, resolution: str | None = None) -> str:
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status not in DONE:
		doc.status = "Resolved"
		doc.resolution_details = resolution
		doc.save()
	return "Resolved"
