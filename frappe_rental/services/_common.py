"""Helpers that several services repeated verbatim (A024).

Only helpers whose bodies were identical live here. Same-named private helpers with different behaviour
(`_check`, `_rows`, `_precision`, `_company`, `_post`) stay in their service; see `website/src/content/docs/reference/decisions.md`.
"""

import frappe
from frappe import _
from frappe.utils import getdate, now_datetime


def day_bounds(as_of=None) -> tuple[str, str]:
	"""Start and end datetime strings of the day of `as_of` (today when empty)."""
	day = getdate(as_of or now_datetime())
	return f"{day} 00:00:00", f"{day} 23:59:59"


def lock_doc(doctype: str, name: str):
	"""Take a row lock on the document, then load it, so concurrent writers queue."""
	frappe.db.sql(f"select name from `tab{doctype}` where name=%s for update", name)
	return frappe.get_doc(doctype, name)


def require_permission(doctype: str, ptype: str, doc=None) -> None:
	if not frappe.has_permission(doctype, ptype, doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def require_any_role(roles) -> None:
	if not set(roles) & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
