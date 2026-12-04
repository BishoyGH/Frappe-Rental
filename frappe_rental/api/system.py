"""System status API (F182, F188, F192): background jobs, lock contention and translations. Admin only."""

import frappe
from frappe import _

from frappe_rental.services import job_monitor, lock_monitor, translations

ROLES = ("Rental Admin", "System Manager")


def _admin() -> None:
	if not set(ROLES) & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def jobs() -> dict:
	_admin()
	return job_monitor.overview()


@frappe.whitelist(methods=["POST"])
def retry_job(job_type: str) -> dict:
	_admin()
	return {"method": job_monitor.retry(job_type)}


@frappe.whitelist(methods=["GET", "POST"])
def locks(days: int = 7) -> dict:
	_admin()
	return lock_monitor.report(max(1, min(int(days), 14)))


@frappe.whitelist(methods=["GET", "POST"])
def translation_report(language: str, search: str | None = None) -> dict:
	_admin()
	return translations.report(language, search)


@frappe.whitelist(methods=["GET", "POST"])
def translation_languages() -> list[str]:
	_admin()
	return translations.languages()


@frappe.whitelist(methods=["POST"])
def save_translation(language: str, source: str, text: str) -> dict:
	_admin()
	return {"name": translations.save(language, source, text)}
