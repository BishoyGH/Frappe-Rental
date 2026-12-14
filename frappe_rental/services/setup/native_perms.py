"""Permissions our roles need on native Frappe and ERPNext DocTypes we extend (Phase 2 of the audit).

Native DocTypes ship with their own permission rows, so rental roles get extra Custom DocPerm rows here.
Letters as in ``permissions.MATRIX``. Idempotent: ``install`` can run on every migrate, ``remove`` on uninstall.
Uses the public ``frappe.permissions`` helpers only.
"""

import frappe
from frappe.permissions import add_permission, update_permission_property

from frappe_rental.services.setup.permissions import PERMS

GRANTS: dict[str, dict[str, str]] = {
	"Auto Email Report": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Issue": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Item": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
		"Rental Provider": "r",
	},
	"Location": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Webhook": {"Rental Admin": "rwcd"},
	"Webhook Request Log": {"Rental Admin": "r"},
}


def install() -> None:
	for doctype, roles in GRANTS.items():
		for role, letters in roles.items():
			add_permission(doctype, role, 0)
			for ch, ptype in PERMS.items():
				if ptype in ("submit", "cancel") and ch not in letters:
					continue
				update_permission_property(doctype, role, 0, ptype, 1 if ch in letters else 0)


def remove() -> int:
	removed = 0
	for doctype, roles in GRANTS.items():
		for role in roles:
			removed += frappe.db.count("Custom DocPerm", {"parent": doctype, "role": role})
			frappe.db.delete("Custom DocPerm", {"parent": doctype, "role": role})
		frappe.clear_cache(doctype=doctype)
	return removed
