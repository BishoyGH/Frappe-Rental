"""One permission guard for every whitelisted endpoint (A006).

Each ``@frappe.whitelist`` function in ``api/`` calls one of these first (or ``frappe.has_permission`` for a
document check). ``tests/test_endpoint_guards.py`` fails for any endpoint that calls none of them, so a new
endpoint cannot ship unguarded. Endpoints open to guests say so with ``allow_guest=True`` and are listed in
that test with the reason.

Role sets come from ``services.setup.ROLES``; System Manager and Administrator always pass.
"""

import frappe
from frappe import _

ADMIN_ROLES = ("Rental Admin", "System Manager")
STAFF_ROLES = (
	"Rental Admin",
	"Rental Manager",
	"Rental Agent",
	"Rental Accountant",
	"Rental Provider",
	"System Manager",
)


def require_signed_in() -> str:
	"""Any logged-in user (customer portal endpoints; ownership is then checked on the document)."""
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Log in to continue"), frappe.PermissionError)
	return user


def require_roles(*roles: str) -> str:
	"""The user must hold one of ``roles`` (Administrator always passes)."""
	user = require_signed_in()
	if user != "Administrator" and not set(roles) & set(frappe.get_roles(user)):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return user


def require_staff() -> str:
	return require_roles(*STAFF_ROLES)


def require_admin() -> str:
	return require_roles(*ADMIN_ROLES)


def require_perm(doctype: str, ptype: str = "read", name: str | None = None) -> None:
	"""Document-level check through Frappe permissions."""
	if not frappe.has_permission(doctype, ptype, name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
