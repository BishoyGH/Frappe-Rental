"""Portal: report an issue during the rental, with a photo (F086).

A signed-in customer reports a problem on a booking that is Confirmed or Checked Out. The photo (JPG, PNG or
PDF up to 5 MB, optional) is a private File. Reporting raises the `issue_reported` event, so staff get an
in-app alert. Staff mark the issue Resolved with a note. A booking can hold 10 open issues at most.
"""

import frappe
from frappe import _

from frappe_rental.services import checkout, events, self_checkin

DOCTYPE = "Rental Issue"
REPORTABLE = ("Confirmed", "Checked Out")
MAX_OPEN = 10


def report(booking_name: str, description: str, photo: str | None = None) -> dict:
	booking = checkout.own_booking(booking_name)
	if booking.docstatus != 1 or booking.status not in REPORTABLE:
		frappe.throw(_("Issues can only be reported on a confirmed or active booking"))
	description = (description or "").strip()
	if len(description) < 5:
		frappe.throw(_("Describe the problem"))
	if frappe.db.count(DOCTYPE, {"rental_booking": booking.name, "status": "Open"}) >= MAX_OPEN:
		frappe.throw(_("This booking already has {0} open issues").format(MAX_OPEN))
	decoded = self_checkin._decode(photo) if photo else None
	with checkout._as_system():  # the booking is the session user's own (own_booking above)
		doc = frappe.get_doc(
			{
				"doctype": DOCTYPE,
				"rental_booking": booking.name,
				"customer": booking.customer,
				"rental_unit": next((ln.rental_unit for ln in booking.lines if ln.rental_unit), None),
				"reported_by": frappe.session.user,
				"description": description[:1000],
				"status": "Open",
			}
		).insert()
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
			doc.db_set("photo", file.file_url)
		events.emit("issue_reported", doc)
	return {"name": doc.name, "status": "Open"}


def mine(booking_name: str) -> list[dict]:
	booking = checkout.own_booking(booking_name)
	return frappe.get_all(
		DOCTYPE,
		filters={"rental_booking": booking.name},
		fields=["name", "description", "status", "resolution", "creation"],
		order_by="creation desc",
	)


def listing(status: str = "Open") -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		filters={"status": status},
		fields=[
			"name",
			"rental_booking",
			"customer",
			"rental_unit",
			"description",
			"status",
			"photo",
			"creation",
		],
		order_by="creation asc",
		limit=200,
	)


def resolve(name: str, resolution: str | None = None) -> str:
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status != "Resolved":
		doc.status = "Resolved"
		doc.resolution = resolution
		doc.save()
	return "Resolved"
