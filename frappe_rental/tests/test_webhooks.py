"""Outgoing webhooks on the native Frappe Webhook (F146, F147, A009)."""

from unittest.mock import MagicMock

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.operations import webhooks

URL = "https://hooks.example.com/rental"


def make_hook(**kw):
	return frappe.get_doc(
		{
			"doctype": "Webhook",
			"__newname": webhooks.new_name(),
			"webhook_doctype": "Rental Event Log",
			"webhook_docevent": "after_insert",
			"request_url": URL,
			"webhook_secret": "s3cret",
			**kw,
		}
	).insert()


def reply(code):
	m = MagicMock(status_code=code, text="")
	m.raise_for_status.side_effect = None if code < 400 else Exception(f"HTTP {code}")
	return m


def run_inline(method, **kwargs):
	"""Frappe v15 queues webhook jobs even in tests; run them here so both versions behave the same."""
	if method.endswith("enqueue_webhook"):
		frappe.get_attr(method)(kwargs["doc"], kwargs["webhook"])


class TestWebhooks(FrappeTestCase):
	def setUp(self):
		self.tag = frappe.generate_hash(length=6)
		frappe.set_user("Administrator")
		frappe.local._webhook_queue = (
			None  # a rolled-back test can leave it filled, and Frappe then never flushes
		)
		frappe.db.delete("Webhook Request Log")
		frappe.db.delete("Webhook", {"webhook_doctype": "Rental Event Log"})

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Webhook Request Log")
		frappe.db.delete("Webhook", {"webhook_doctype": "Rental Event Log"})
		frappe.db.commit()  # the tests committed to send webhooks; leave no endpoint behind

	def test_url_and_event_names_are_validated(self):
		for bad in (
			{"request_url": "http://example.com/x"},
			{"request_url": "https://localhost/x"},
			{"rental_events": "no_such_event"},
		):
			with self.assertRaises(frappe.ValidationError):
				make_hook(**bad)

	def test_hook_is_configured_from_the_event_list(self):
		hook = make_hook(rental_events="order_cancelled, overdue")
		self.assertEqual(hook.webhook_docevent, "after_insert")
		self.assertEqual(hook.condition, 'doc.event in ["order_cancelled", "overdue"]')
		self.assertEqual(hook.enable_security, 1)
		self.assertEqual(make_hook().condition, "")  # empty list = every event
		self.assertEqual(make_hook(webhook_secret=None).enable_security, 0)
