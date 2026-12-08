"""Options that used to live only on the desk form of Rental Settings (F323): the report pack chooser,
archiving and the link to the hourly rate rules. Read by staff, saved by those who may edit the settings."""

import frappe
from frappe import _
from frappe.utils import cint

from frappe_rental.services.operations import report_packs


def _staff() -> None:
	if not frappe.has_permission("Rental Booking", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _read() -> dict:
	off = report_packs.turned_off()
	return {
		"archive_after_days": cint(frappe.db.get_single_value("Rental Settings", "archive_after_days")),
		"archive_with_invoices": cint(frappe.db.get_single_value("Rental Settings", "archive_with_invoices")),
		"packs": [
			{**report_packs.pack_info(p), "on": p not in off, "core": p == "core"}
			for p in report_packs.all_packs()
		],
		"can_edit": bool(frappe.has_permission("Rental Settings", "write")),
	}


@frappe.whitelist(methods=["GET", "POST"])
def get() -> dict:
	_staff()
	return _read()


@frappe.whitelist(methods=["POST"])
def save(
	archive_after_days: int = 0, archive_with_invoices: int = 0, packs_off: str | list | None = None
) -> dict:
	"""``packs_off`` is a list (or JSON list) of pack keys to hide."""
	if not frappe.has_permission("Rental Settings", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if isinstance(packs_off, str):
		packs_off = frappe.parse_json(packs_off) if packs_off.strip() else []
	packs_off = list(packs_off or [])
	days = cint(archive_after_days)
	if days < 0:
		frappe.throw(_("Days cannot be negative"))
	unknown = set(packs_off) - set(report_packs.all_packs())
	if unknown:
		frappe.throw(_("Unknown report pack: {0}").format(", ".join(sorted(unknown))))
	doc = frappe.get_doc("Rental Settings")
	doc.archive_after_days = days
	doc.archive_with_invoices = 1 if cint(archive_with_invoices) else 0
	doc.report_packs_off = "\n".join(sorted(set(packs_off) - {"core"}))
	doc.save()
	return _read()
