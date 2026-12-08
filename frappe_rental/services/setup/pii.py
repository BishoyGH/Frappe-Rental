"""Masking of ID numbers with a reveal log (F171).

Staff screens get ID numbers masked (``••••1234``). ``reveal`` returns the full value to Rental Admin, Manager
or System Manager only, needs a reason and writes a Comment on the document saying who revealed which field and
why, so every reveal can be audited. Masking is by field, listed in ``MASKED``.
"""

import frappe
from frappe import _

MASKED = {"Rental Check In": ("id_number",)}
ROLES = ("Rental Admin", "Rental Manager", "System Manager")
KEEP = 4


def mask(value) -> str:
	text = (value or "").strip()
	if not text:
		return ""
	return "•" * max(4, len(text) - KEEP) + text[-KEEP:] if len(text) > KEEP else "•" * len(text)


def masked(doctype: str, name: str) -> dict:
	"""The document's masked fields only, for display; needs read permission."""
	fields = MASKED.get(doctype)
	if not fields:
		frappe.throw(_("{0} has no masked fields").format(doctype))
	if not frappe.has_permission(doctype, "read", doc=name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	values = frappe.db.get_value(doctype, name, list(fields), as_dict=True) or {}
	return {f: mask(values.get(f)) for f in fields}


def reveal(doctype: str, name: str, field: str, reason: str) -> str:
	if field not in MASKED.get(doctype, ()):
		frappe.throw(_("{0} is not a masked field").format(field))
	if not set(ROLES) & set(frappe.get_roles()) or not frappe.has_permission(doctype, "read", doc=name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if not (reason or "").strip():
		frappe.throw(_("A reason is required to reveal this value"))
	value = frappe.db.get_value(doctype, name, field)
	frappe.get_doc(doctype, name).add_comment(
		"Info", _("{0} revealed {1}. Reason: {2}").format(frappe.session.user, field, reason.strip())
	)
	return value or ""


def reveal_log(doctype: str, name: str) -> list[dict]:
	if not frappe.has_permission(doctype, "read", doc=name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": doctype,
			"reference_name": name,
			"comment_type": "Info",
			"content": ["like", "% revealed %"],
		},
		fields=["creation", "content"],
		order_by="creation desc",
	)
