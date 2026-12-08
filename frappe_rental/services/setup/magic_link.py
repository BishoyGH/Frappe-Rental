"""Magic-link login for guests (F084).

Frappe already emails a one-time sign-in link from the login page ("Login with Email Link") once
``login_with_email_link`` is on in System Settings. Guests created at checkout have a portal user, so they can
sign in without a password. ``enable`` turns it on with a short expiry; ``status`` reports where it stands. Needs
the System Manager role.
"""

import frappe
from frappe import _
from frappe.utils import cint

DEFAULT_EXPIRY_MINUTES = 10
MAX_EXPIRY_MINUTES = 60


def status() -> dict:
	return {
		"enabled": cint(frappe.db.get_single_value("System Settings", "login_with_email_link")),
		"expiry_minutes": cint(frappe.db.get_single_value("System Settings", "login_with_email_link_expiry")),
	}


def enable(on: bool = True, expiry_minutes: int = DEFAULT_EXPIRY_MINUTES) -> dict:
	expiry = cint(expiry_minutes)
	if not 1 <= expiry <= MAX_EXPIRY_MINUTES:
		frappe.throw(_("Expiry must be between 1 and {0} minutes").format(MAX_EXPIRY_MINUTES))
	frappe.db.set_single_value(
		"System Settings",
		{"login_with_email_link": 1 if on else 0, "login_with_email_link_expiry": expiry},
	)
	return status()
