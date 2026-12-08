"""Outgoing webhooks on the native Frappe Webhook (F146, F147, A009)."""

import json
from unittest.mock import MagicMock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import webhooks as api
from frappe_rental.services.operations import events, webhooks
from frappe_rental.services.setup import secret_rotation
from frappe_rental.tests.test_contract_views import active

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
		hook = make_hook(rental_events="sla_breached, overdue")
		self.assertEqual(hook.webhook_docevent, "after_insert")
		self.assertEqual(hook.condition, 'doc.event in ["sla_breached", "overdue"]')
		self.assertEqual(hook.enable_security, 1)
		self.assertEqual(make_hook().condition, "")  # empty list = every event
		self.assertEqual(make_hook(webhook_secret=None).enable_security, 0)

	def test_event_posts_signed_body_once_and_filters(self):
		make_hook(rental_events="sla_breached")
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		with (
			patch("requests.request", return_value=reply(200)) as post,
			patch("frappe.enqueue", side_effect=run_inline),
		):
			events.emit("sla_breached", doc, key=f"wh1{self.tag}")
			events.emit("sla_breached", doc, key=f"wh1{self.tag}")  # fires once
			events.emit("overdue", doc, key=f"wh2{self.tag}")  # not subscribed
			frappe.db.commit()  # Frappe sends webhooks after the commit
		post.assert_called_once()
		kwargs = post.call_args.kwargs
		self.assertEqual(kwargs["url"], URL)
		self.assertIn("X-Frappe-Webhook-Signature", kwargs["headers"])
		data = json.loads(kwargs["data"])
		self.assertEqual((data["event"], data["data"]["name"]), ("sla_breached", doc.name))
		self.assertEqual(api.delivery_list()[0]["status"], "Delivered")

	def test_failure_is_logged_and_does_not_break_the_action(self):
		make_hook()
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		with (
			patch("requests.request", return_value=reply(500)),
			patch("frappe.integrations.doctype.webhook.webhook.sleep"),
			patch("frappe.enqueue", side_effect=run_inline),
		):
			events.emit("sla_breached", doc, key=f"wh3{self.tag}")
			frappe.db.commit()  # Frappe sends webhooks after the commit
		rows = api.delivery_list(status="Failed")
		self.assertTrue(rows)
		self.assertEqual(rows[0]["event"], "sla_breached")
		self.assertEqual(api.delivery_list(status="Delivered"), [])

	def test_endpoints_secret_rotation_and_permissions(self):
		out = api.save_webhook(URL, "overdue", "k")
		self.assertEqual([e["events"] for e in api.webhook_list()["endpoints"]], ["overdue"])
		self.assertEqual(api.set_webhook_enabled(out["name"], 0)["enabled"], 0)
		self.assertIn("booking_confirmed", [c["event"] for c in api.webhook_list()["catalogue"]])
		new = secret_rotation.rotate_webhook_secret(out["name"])["secret"]
		self.assertEqual(
			frappe.utils.password.get_decrypted_password("Webhook", out["name"], "webhook_secret"), new
		)
		other = frappe.get_doc(
			{
				"doctype": "Webhook",
				"__newname": "T other",
				"webhook_doctype": "ToDo",
				"webhook_docevent": "after_insert",
				"request_url": URL,
			}
		).insert()
		with self.assertRaises(frappe.PermissionError):  # a webhook that is not ours is left alone
			secret_rotation.rotate_webhook_secret(other.name)
		other.delete()
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.webhook_list()
