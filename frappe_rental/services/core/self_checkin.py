"""Customer self check-in before arrival (F069): ID details, an ID document and a typed signature.

The customer, signed in to the portal, submits once per booking. The ID image or PDF arrives as a data URL and
is stored as a private File on the check-in record, so only staff can open it. Staff then mark the check-in
Verified or Rejected (a rejected one can be submitted again). Ownership goes through ``checkout.own_booking``.
"""

import base64
import binascii
import re

import frappe
from frappe import _
from frappe.utils import now_datetime

from frappe_rental.services.core import checkout

DOCTYPE = "Rental Check In"
ID_TYPES = ("National ID", "Passport", "Driving licence")
MAX_BYTES = 5 * 1024 * 1024
TYPES = {"image/jpeg": "jpg", "image/png": "png", "application/pdf": "pdf"}


def _decode(data_url: str) -> tuple[bytes, str]:
	match = re.fullmatch(r"data:([\w/+.-]+);base64,([A-Za-z0-9+/=\s]+)", data_url or "")
	if not match or match.group(1) not in TYPES:
		frappe.throw(_("Upload the ID as a JPG, PNG or PDF file"))
	try:
		content = base64.b64decode(match.group(2), validate=False)
	except (binascii.Error, ValueError):
		frappe.throw(_("The ID file could not be read"))
	if not content or len(content) > MAX_BYTES:
		frappe.throw(_("The ID file must be under 5 MB"))
	return content, TYPES[match.group(1)]


def status(name: str) -> dict:
	doc = checkout.own_booking(name)
	row = frappe.db.get_value(
		DOCTYPE, {"rental_booking": doc.name}, ["name", "status", "signed_on", "note"], as_dict=True
	)
	return {"booking": doc.name, "check_in": row}


def submit(name: str, id_type: str, id_number: str, id_file: str, signed_by: str, accept: bool) -> dict:
	booking = checkout.own_booking(name)
	if booking.docstatus == 2 or booking.status in ("Cancelled", "Returned", "Closed"):
		frappe.throw(_("This booking can no longer be checked in"))
	if id_type not in ID_TYPES:
		frappe.throw(_("Choose an ID type"))
	id_number = (id_number or "").strip()
	signed_by = (signed_by or "").strip()
	if not id_number or not signed_by:
		frappe.throw(_("ID number and your name are required"))
	if not accept:
		frappe.throw(_("Accept the check-in declaration to continue"))
	content, ext = _decode(id_file)
	existing = frappe.db.get_value(
		DOCTYPE, {"rental_booking": booking.name}, ["name", "status"], as_dict=True
	)
	if existing and existing.status != "Rejected":
		frappe.throw(_("This booking is already checked in"))
	with checkout._as_system():  # the booking is the session user's own (own_booking above)
		doc = frappe.get_doc(DOCTYPE, existing.name) if existing else frappe.new_doc(DOCTYPE)
		doc.update(
			{
				"rental_booking": booking.name,
				"customer": booking.customer,
				"status": "Submitted",
				"id_type": id_type,
				"id_number": id_number,
				"signed_by": signed_by,
				"signed_on": now_datetime(),
				"signer_ip": getattr(frappe.local, "request_ip", None),
				"verified_by": None,
				"verified_on": None,
			}
		)
		doc.save() if existing else doc.insert()
		file = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": f"{doc.name}-id.{ext}",
				"attached_to_doctype": DOCTYPE,
				"attached_to_name": doc.name,
				"attached_to_field": "id_document",
				"is_private": 1,
				"content": content,
			}
		).insert()
		doc.db_set("id_document", file.file_url)
	return {"check_in": doc.name, "status": "Submitted"}


def verify(name: str, approved: bool, note: str | None = None) -> str:
	"""Staff decision. Deciding twice the same way changes nothing."""
	doc = frappe.get_doc(DOCTYPE, name)
	outcome = "Verified" if approved else "Rejected"
	if doc.status == outcome:
		return outcome
	if not approved and not (note or "").strip():
		frappe.throw(_("Say what the customer should fix"))
	doc.db_set(
		{
			"status": outcome,
			"note": note,
			"verified_by": frappe.session.user,
			"verified_on": now_datetime(),
		}
	)
	return outcome
