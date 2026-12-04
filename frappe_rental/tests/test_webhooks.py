"""Outgoing webhooks: signed payloads, delivery log, retry (F146, F147)."""

import json
import time
from unittest.mock import MagicMock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import webhooks as api
from frappe_rental.services import events, webhooks
from frappe_rental.tests.test_contract_views import active

URL = "https://hooks.example.com/rental"


def make_hook(**kw):
	return frappe.get_doc(
		{"doctype": "Rental Webhook", "title": "T Hook", "url": URL, "secret": "s3cret", **kw}
	).insert()


def reply(code):
	return MagicMock(status_code=code)


class TestWebhooks(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Webhook Delivery")
		frappe.db.delete("Rental Webhook")

	def test_signature_roundtrip_and_replay(self):
		stamp = int(time.time())
		sig = webhooks.sign("k", stamp, "{}")
		self.assertTrue(webhooks.verify("k", stamp, "{}", sig))
		self.assertFalse(webhooks.verify("other", stamp, "{}", sig))
		self.assertFalse(webhooks.verify("k", stamp, "{ }", sig))
		old = stamp - 3600
		self.assertFalse(webhooks.verify("k", old, "{}", webhooks.sign("k", old, "{}")))

	def test_url_and_event_names_are_validated(self):
		for bad in (
			{"url": "http://example.com/x"},
			{"url": "https://localhost/x"},
			{"events": "no_such_event"},
		):
			with self.assertRaises(frappe.ValidationError):
				make_hook(**bad)

	def test_event_delivers_signed_once_and_filters(self):
		make_hook(events="sla_breached")
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		with patch.object(webhooks, "_post", return_value=reply(200)) as post:
			events.emit("sla_breached", doc, key="wh1")
			events.emit("sla_breached", doc, key="wh1")  # fires once
			events.emit("overdue", doc, key="wh2")  # not subscribed
		post.assert_called_once()
		url, body, headers = post.call_args.args
		self.assertEqual(url, URL)
		self.assertEqual(headers["X-Rental-Event"], "sla_breached")
		self.assertTrue(
			webhooks.verify("s3cret", headers["X-Rental-Timestamp"], body, headers["X-Rental-Signature"])
		)
		data = json.loads(body)
		self.assertEqual((data["event"], data["data"]["name"]), ("sla_breached", doc.name))
		row = api.delivery_list()[0]
		self.assertEqual((row["status"], row["attempts"], row["response_code"]), ("Delivered", 1, 200))

	def test_failure_is_logged_and_retried(self):
		make_hook()
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		with patch.object(webhooks, "_post", return_value=reply(500)):
			events.emit("sla_breached", doc, key="wh3")  # the action itself is not broken
		row = api.delivery_list(status="Failed")[0]
		self.assertEqual((row["attempts"], row["error"]), (1, "HTTP 500"))
		with patch.object(webhooks, "_post", side_effect=OSError("down")):
			self.assertEqual(api.retry_delivery(row["name"])["status"], "Failed")
		with patch.object(webhooks, "_post", return_value=reply(204)) as post:
			self.assertEqual(webhooks.retry_failed(), 1)
		self.assertEqual(post.call_args.args[2]["X-Rental-Delivery"], row["name"])  # same id on every try
		self.assertEqual(frappe.db.get_value("Rental Webhook Delivery", row["name"], "attempts"), 3)
		with self.assertRaises(frappe.ValidationError):  # only failed ones retry
			api.retry_delivery(row["name"])

	def test_attempts_are_capped_ping_and_permissions(self):
		hook = make_hook()
		with patch.object(webhooks, "_post", return_value=reply(200)):
			self.assertEqual(api.ping_webhook(hook.name)["status"], "Delivered")
		frappe.db.set_value(
			"Rental Webhook Delivery",
			{"rental_webhook": hook.name},
			{"status": "Failed", "attempts": webhooks.MAX_ATTEMPTS},
		)
		with patch.object(webhooks, "_post") as post:
			self.assertEqual(webhooks.retry_failed(), 0)
		post.assert_not_called()
		self.assertIn("booking_confirmed", [c["event"] for c in api.webhook_list()["catalogue"]])
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.webhook_list()
