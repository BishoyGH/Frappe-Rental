"""Two-factor enforcement for staff roles (F170).

Frappe applies two-factor login to roles whose ``two_factor_auth`` flag is on, once it is enabled in System
Settings. ``enforce`` turns both on for the rental staff roles; ``status`` reports where things stand. Needs the
System Manager role.
"""

import frappe

STAFF_ROLES = ("Rental Admin", "Rental Manager", "Rental Agent")


def status() -> dict:
	return {
		"enabled": int(frappe.db.get_single_value("System Settings", "enable_two_factor_auth") or 0),
		"roles": {r: int(frappe.db.get_value("Role", r, "two_factor_auth") or 0) for r in _roles()},
	}


def _roles() -> list[str]:
	return [r for r in STAFF_ROLES if frappe.db.exists("Role", r)]


def enforce(enable: bool = True) -> dict:
	value = 1 if enable else 0
	for role in _roles():
		frappe.db.set_value("Role", role, "two_factor_auth", value)
	if enable:
		frappe.db.set_single_value("System Settings", "enable_two_factor_auth", 1)
	return status()
