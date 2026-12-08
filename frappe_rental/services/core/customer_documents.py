"""Online document upload with a staff verification queue (F070).

A signed-in customer uploads an ID card, passport or driving licence (JPG, PNG or PDF, up to 5 MB) once, for
the account rather than a booking. The file is private. Staff see a queue of Pending documents and mark each
Verified or Rejected (with a reason); a rejected upload can be replaced. Uploading the same type again
replaces the earlier one that is not Verified; a Verified document stays until it expires or staff reject it.
"""

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now_datetime, nowdate

from frappe_rental.services.core import checkout, self_checkin

DOCTYPE = "Rental Customer Document"
TYPES = ("ID card", "Passport", "Driving licence", "Other")
MAX_PER_CUSTOMER = 20


def _mine(customer: str | None) -> str:
	mine = checkout.my_customers()
	if not mine or (customer and customer not in mine):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return customer or mine[0]


def listing(customer: str | None = None) -> list[dict]:
	customer = _mine(customer)
	return frappe.get_all(
		DOCTYPE,
		filters={"customer": customer},
		fields=["name", "document_type", "status", "expires_on", "note", "creation"],
		order_by="creation desc",
	)


def upload(
	document_type: str, file_data: str, expires_on: str | None = None, customer: str | None = None
) -> dict:
	customer = _mine(customer)
	if document_type not in TYPES:
		frappe.throw(_("Choose a document type"))
	if expires_on and getdate(expires_on) < getdate(nowdate()):
		frappe.throw(_("That document has already expired"))
	if frappe.db.count(DOCTYPE, {"customer": customer}) >= MAX_PER_CUSTOMER:
		frappe.throw(_("You have reached the limit of {0} documents").format(MAX_PER_CUSTOMER))
	content, ext = self_checkin._decode(file_data)
	with checkout._as_system():  # the customer is the session user's own (_mine above)
		for old in frappe.get_all(
			DOCTYPE,
			filters={"customer": customer, "document_type": document_type, "status": ["!=", "Verified"]},
			pluck="name",
		):
			frappe.delete_doc(DOCTYPE, old)
		doc = frappe.get_doc(
			{
				"doctype": DOCTYPE,
				"customer": customer,
				"document_type": document_type,
				"status": "Pending",
				"expires_on": expires_on or None,
			}
		).insert()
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
		doc.db_set("file", file.file_url)
	return {"name": doc.name, "status": "Pending"}


def queue(status: str = "Pending", limit: int = 100) -> list[dict]:
	"""Staff: documents waiting for a decision (oldest first)."""
	return frappe.get_list(
		DOCTYPE,
		filters={"status": status},
		fields=["name", "customer", "document_type", "status", "expires_on", "file", "creation", "note"],
		order_by="creation asc",
		limit=max(1, min(int(limit), 500)),
	)


def verify(name: str, approved: bool, note: str | None = None) -> str:
	"""Staff decision. Deciding twice the same way changes nothing; a rejection needs a reason."""
	doc = frappe.get_doc(DOCTYPE, name)
	outcome = "Verified" if approved else "Rejected"
	if doc.status == outcome:
		return outcome
	if not approved and not (note or "").strip():
		frappe.throw(_("Say what the customer should fix"))
	doc.db_set(
		{"status": outcome, "note": note, "verified_by": frappe.session.user, "verified_on": now_datetime()}
	)
	return outcome


def expiring(days: int = 30) -> list[dict]:
	"""Verified documents that expire within `days`."""
	return frappe.get_all(
		DOCTYPE,
		filters={"status": "Verified", "expires_on": ["between", [nowdate(), add_days(nowdate(), days)]]},
		fields=["name", "customer", "document_type", "expires_on"],
		order_by="expires_on asc",
	)
