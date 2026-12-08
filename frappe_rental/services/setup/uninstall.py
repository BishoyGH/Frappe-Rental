"""Remove what the app added outside its own DocTypes when it is uninstalled (A005).

Frappe deletes the app's DocTypes and module records itself. Custom fields on ERPNext DocTypes,
Print Formats, Notifications, roles, the accounting dimension and the workspace are ours to remove.
Idempotent: safe to run twice.
"""

import frappe

from frappe_rental.services.operations.events import TEMPLATES
from frappe_rental.services.setup import native_perms
from frappe_rental.services.setup.custom_fields import CUSTOM_FIELDS
from frappe_rental.services.setup.modules import MODULES
from frappe_rental.services.setup.print_layouts import DEFAULTS
from frappe_rental.services.setup.setup import ROLES


def remove_all() -> dict:
	removed = {
		"custom_fields": 0,
		"print_formats": 0,
		"notifications": 0,
		"roles": 0,
		"workspaces": 0,
		"permissions": 0,
	}
	for doctype, fields in CUSTOM_FIELDS.items():
		for f in fields:
			name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": f["fieldname"]})
			if name:
				frappe.delete_doc(
					"Custom Field", name, force=True, ignore_permissions=True
				)  # uninstall, no user
				removed["custom_fields"] += 1
		frappe.clear_cache(doctype=doctype)
	_remove_dimension()
	removed["permissions"] = native_perms.remove()
	for name in DEFAULTS:
		if frappe.db.exists("Print Format", name):
			frappe.delete_doc("Print Format", name, force=True, ignore_permissions=True)  # uninstall, no user
			removed["print_formats"] += 1
	for name, _msg in TEMPLATES.values():
		if frappe.db.exists("Notification", name):
			frappe.delete_doc("Notification", name, force=True, ignore_permissions=True)  # uninstall, no user
			removed["notifications"] += 1
	for workspace in MODULES:
		if frappe.db.exists("Workspace", workspace):
			frappe.delete_doc(
				"Workspace", workspace, force=True, ignore_permissions=True
			)  # uninstall, no user
			removed["workspaces"] += 1
	for role in ROLES:
		if frappe.db.exists("Role", role):
			frappe.db.delete("Has Role", {"role": role})
			frappe.delete_doc("Role", role, force=True, ignore_permissions=True)  # uninstall, no user
			removed["roles"] += 1
	return removed


def _remove_dimension() -> None:
	name = frappe.db.get_value("Accounting Dimension", {"document_type": "Rental Type"})
	if name:
		frappe.delete_doc(
			"Accounting Dimension", name, force=True, ignore_permissions=True
		)  # uninstall, no user


def before_uninstall() -> None:
	remove_all()
