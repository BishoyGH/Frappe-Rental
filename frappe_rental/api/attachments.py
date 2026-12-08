"""Staff attachments on rental documents (F104)."""

import frappe
from frappe import _

from frappe_rental.services.setup import attachments


def _doc(doctype: str, name: str, ptype: str):
	if doctype not in attachments.DOCTYPES:
		frappe.throw(_("Files cannot be attached to this document type"))
	doc = frappe.get_doc(doctype, name)
	if not frappe.has_permission(doctype, ptype, doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return doc


@frappe.whitelist(methods=["GET", "POST"])
def list_files(doctype: str, name: str) -> list[dict]:
	return attachments.listing(_doc(doctype, name, "read"))


@frappe.whitelist(methods=["POST"])
def add_file(doctype: str, name: str, file_name: str, data_url: str) -> dict:
	return attachments.add(_doc(doctype, name, "write"), file_name, data_url)
