"""Per-customer language on notifications and documents (F199).

ERPNext's Customer has a ``language`` field. ``using`` switches ``frappe.local.lang`` to it while a rental event
is recorded and dispatched, so Notification templates, WhatsApp and staff messages rendered in that window use the
customer's language through ``_()``. It falls back to the site language when the customer has none, or the
language is disabled, and always restores the previous language.
"""

from contextlib import contextmanager

import frappe


def language_for(customer: str | None) -> str | None:
	"""The customer's enabled language code, or None to keep the current one."""
	if not customer:
		return None
	lang = frappe.db.get_value("Customer", customer, "language")
	if lang and frappe.db.get_value("Language", lang, "enabled"):
		return lang
	return None


@contextmanager
def using(customer: str | None):
	lang = language_for(customer)
	previous = frappe.local.lang
	if lang:
		frappe.local.lang = lang
	try:
		yield lang or previous
	finally:
		frappe.local.lang = previous
