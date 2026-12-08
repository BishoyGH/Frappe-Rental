"""Consent records per customer (F179): marketing consent and the terms version accepted, with the time.

``record`` only writes when something changed, so calling it twice with the same answer keeps the original
timestamp. Every change also adds an Info comment to the customer, so there is a trail of who changed what.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

MAX_VERSION = 40


def record(customer: str, marketing: bool | None = None, terms_version: str | None = None) -> dict:
	if not frappe.db.exists("Customer", customer):
		frappe.throw(_("Customer {0} not found").format(customer))
	terms_version = (terms_version or "").strip() or None
	if terms_version and len(terms_version) > MAX_VERSION:
		frappe.throw(_("The terms version is too long"))
	current = status(customer)
	changes = {}
	if marketing is not None and int(bool(marketing)) != current["marketing_consent"]:
		changes["rental_marketing_consent"] = int(bool(marketing))
	if terms_version and terms_version != current["terms_version"]:
		changes["rental_terms_version"] = terms_version
	if changes:
		changes["rental_consent_on"] = now_datetime()
		frappe.db.set_value("Customer", customer, changes)
		frappe.get_doc("Customer", customer).add_comment(
			"Info", _("Consent updated: {0}").format(", ".join(f"{k}={v}" for k, v in changes.items()))
		)
	return status(customer)


def status(customer: str) -> dict:
	row = frappe.db.get_value(
		"Customer",
		customer,
		["rental_marketing_consent", "rental_terms_version", "rental_consent_on"],
		as_dict=True,
	)
	return {
		"marketing_consent": int(row.rental_marketing_consent or 0),
		"terms_version": row.rental_terms_version,
		"recorded_on": row.rental_consent_on,
	}
