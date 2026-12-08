"""Customer documents (F070): the customer uploads, staff verify."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.core import customer_documents as svc


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to manage your documents"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def mine() -> list[dict]:
	require_signed_in()
	_signed_in()
	return svc.listing()


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def upload_document(document_type: str, file_data: str, expires_on: str | None = None) -> dict:
	require_signed_in()
	_signed_in()
	return svc.upload(document_type, file_data, expires_on)


@frappe.whitelist(methods=["GET", "POST"])
def verification_queue(status: str = "Pending") -> list[dict]:
	if status not in ("Pending", "Verified", "Rejected") or not frappe.has_permission(svc.DOCTYPE, "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return svc.queue(status)


@frappe.whitelist(methods=["POST"])
def verify_document(name: str, approved: bool, note: str | None = None) -> dict:
	if not frappe.has_permission(svc.DOCTYPE, "write", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"status": svc.verify(name, bool(frappe.parse_json(approved)), note)}
