"""Slack and Teams webhooks (F118)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.operations import chat_webhooks, events
from frappe_rental.tests.alert_helpers import active

URL = "https://hooks.slack.com/services/T000/B000/XXXX"


def set_hook(url=URL, events_text=""):
	frappe.db.set_single_value(
		"Rental Settings", {"chat_webhook_url": url, "chat_webhook_events": events_text}
	)


class TestChatWebhooks(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Automation Rule")  # a lingering "Post to chat" rule would post as well

	def test_posts_alert_events_once(self):
		set_hook()
		doc = active()
		with patch.object(chat_webhooks, "_post") as post:
			events.emit("overdue", doc, key="w1")
			events.emit("overdue", doc, key="w1")
		post.assert_called_once()
		url, body = post.call_args.args
		self.assertEqual(url, URL)
		self.assertIn(doc.name, body["text"])

	def test_event_filter_and_off_switch(self):
		doc = active()
		with patch.object(chat_webhooks, "_post") as post:
			set_hook(url="")
			events.emit("overdue", doc, key="w2")
			set_hook(events_text="invoice_created, order_signed")
			events.emit("overdue", doc, key="w3")
		post.assert_not_called()

	def test_failure_never_breaks_the_event(self):
		set_hook()
		doc = active()
		with patch.object(chat_webhooks, "_post", side_effect=OSError("down")):
			self.assertTrue(events.emit("overdue", doc, key="w4"))

	def test_url_validation(self):
		for bad in (
			"http://hooks.slack.com/x",
			"https://localhost/x",
			"https://10.0.0.5/x",
			"ftp://a.b/x",
			"",
		):
			with self.subTest(bad), self.assertRaises(frappe.ValidationError):
				chat_webhooks.validate_url(bad)
		self.assertEqual(chat_webhooks.validate_url(URL), URL)
		settings = frappe.get_single("Rental Settings")
		settings.chat_webhook_url = "http://insecure.example.com"
		with self.assertRaises(frappe.ValidationError):
			settings.save()
