"""Staff-editable customer billing and message settings: invoice batching (F049) and message language."""

import frappe
from frappe import _

BATCH_CHOICES = ("", "Weekly", "Monthly")
FIELDS = {"invoice_batch": "rental_invoice_batch", "notify_language": "rental_notify_language"}


def get(customer: str) -> dict:
	doc = frappe.get_doc("Customer", customer)
	doc.check_permission("read")
	return {k: doc.get(f) or "" for k, f in FIELDS.items()} | {
		"batch_choices": [c for c in BATCH_CHOICES if c]
	}


def save(customer: str, invoice_batch: str | None = None, notify_language: str | None = None) -> dict:
	doc = frappe.get_doc("Customer", customer)
	doc.check_permission("write")
	if invoice_batch is not None:
		if invoice_batch not in BATCH_CHOICES:
			frappe.throw(_("Invoice batching must be Weekly, Monthly or empty"))
		doc.rental_invoice_batch = invoice_batch
	if notify_language is not None:
		code = notify_language.strip()
		if code and not frappe.db.exists("Language", code):
			frappe.throw(_("Unknown language {0}").format(code))
		doc.rental_notify_language = code
	doc.save()
	return get(customer)
