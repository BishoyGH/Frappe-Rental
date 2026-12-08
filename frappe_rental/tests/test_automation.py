"""Rule engine (F241)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.operations import automation, chat_webhooks, events
from frappe_rental.tests.test_contract_views import active
from frappe_rental.tests.test_staff_alerts import staff_user, unread


def rule(**kw):
	values = {
		"doctype": "Rental Automation Rule",
		"title": f"R-{frappe.generate_hash(length=6)}",
		"event": "sla_breached",
		"action": "Add tag",
		"action_value": "urgent-t241",
	}
	values.update(kw)
	return frappe.get_doc(values).insert()


class TestAutomation(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def tags(self, doc):
		return frappe.get_all(
			"Tag Link", filters={"document_type": doc.doctype, "document_name": doc.name}, pluck="tag"
		)

	def test_condition_decides_and_each_event_fires_once(self):
		doc = active(sla_response_hours=1, sla_resolution_hours=8)
		yes = rule(condition_field="sla_resolution_hours", condition_op=">=", condition_value="4")
		no = rule(
			condition_field="sla_resolution_hours",
			condition_op="<",
			condition_value="4",
			action_value="no-t241",
		)
		events.emit("sla_breached", doc, key="a1")
		events.emit("sla_breached", doc, key="a1")  # the event fires once, so the rules do too
		self.assertIn("urgent-t241", self.tags(doc))
		self.assertNotIn("no-t241", self.tags(doc))
		self.assertEqual(frappe.db.get_value("Rental Automation Rule", yes.name, "runs"), 1)
		self.assertFalse(frappe.db.get_value("Rental Automation Rule", no.name, "runs"))

	def test_notify_role_and_chat_actions(self):
		manager = staff_user("Rental Manager")
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		rule(action="Notify role", action_value="Rental Manager", title="Tell managers")
		rule(action="Post to chat", action_value="SLA breached!", title="Chat it")
		frappe.db.set_single_value(
			"Rental Settings", "chat_webhook_url", "https://hooks.slack.com/services/T/B/X"
		)
		with patch.object(chat_webhooks, "_post") as post:
			events.emit("sla_breached", doc, key="a2")
		self.assertTrue(any("Tell managers" in s for s in unread(manager, doc.name)))
		texts = [c.args[1]["text"] for c in post.call_args_list]
		self.assertTrue(any("SLA breached!" in t for t in texts))

	def test_validation_and_failures_are_contained(self):
		for bad in (
			dict(action_value=""),
			dict(action="Notify role", action_value="No Such Role"),
			dict(condition_value="x"),  # value without a field
			dict(condition_field="status", condition_op="~"),
		):
			with self.subTest(bad), self.assertRaises(frappe.ValidationError):
				rule(**bad)
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		rule(condition_field="no_such_field", condition_value="x", action_value="never-t241")
		with patch.object(automation, "_apply", side_effect=RuntimeError("boom")):
			rule(title="Always breaks")
			self.assertTrue(events.emit("sla_breached", doc, key="a3"))  # the business action still succeeds
		self.assertNotIn("never-t241", self.tags(doc))
