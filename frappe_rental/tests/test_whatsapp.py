"""WhatsApp notifications (F109)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services import events, whatsapp
from frappe_rental.tests.test_contract_views import active


class TestWhatsApp(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		settings = frappe.get_single("Rental Settings")
		settings.whatsapp_provider = "Cloud API"
		settings.whatsapp_phone_number_id = "1234"
		settings.whatsapp_token = "tok"
		settings.whatsapp_templates = "sla_breached=sla_alert:ar\nbogus line"
		settings.save()

	def tearDown(self):
		frappe.db.set_single_value("Rental Settings", "whatsapp_provider", None)

	def test_parse_and_number(self):
		self.assertEqual(
			whatsapp.parse_templates("a=t1\nb = t2:ar\nnope"), {"a": ("t1", "en"), "b": ("t2", "ar")}
		)
		self.assertEqual(whatsapp.normalise_number("+20 100 123 4567"), "201001234567")
		self.assertIsNone(whatsapp.normalise_number("12"))

	def test_sent_only_with_opt_in_and_once(self):
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		customer = doc.customer
		frappe.db.set_value(
			"Customer", customer, {"rental_whatsapp_number": "+201001234567", "rental_whatsapp_opt_in": 0}
		)
		with patch.object(whatsapp.CloudApiAdapter, "_post", return_value={}) as post:
			events.emit("sla_breached", doc, key="wa0")
			post.assert_not_called()  # no opt-in
			frappe.db.set_value("Customer", customer, "rental_whatsapp_opt_in", 1)
			events.emit("sla_breached", doc, key="wa1")
			events.emit("sla_breached", doc, key="wa1")  # same event key: once
			events.emit("contract_signed", doc, key="wa2")  # no template mapped
		post.assert_called_once()
		phone_id, token, body = post.call_args.args
		self.assertEqual((phone_id, token, body["to"]), ("1234", "tok", "201001234567"))
		self.assertEqual(body["template"]["name"], "sla_alert")
		self.assertEqual(body["template"]["language"]["code"], "ar")
		texts = [p["text"] for p in body["template"]["components"][0]["parameters"]]
		self.assertEqual(texts[1], doc.name)

	def test_failure_does_not_break_event(self):
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		frappe.db.set_value(
			"Customer", doc.customer, {"rental_whatsapp_number": "+201001234567", "rental_whatsapp_opt_in": 1}
		)
		with patch.object(whatsapp.CloudApiAdapter, "_post", side_effect=RuntimeError("down")):
			self.assertTrue(events.emit("sla_breached", doc, key="wa3"))

	def test_customer_preferences(self):
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		frappe.db.set_value(
			"Customer",
			doc.customer,
			{
				"rental_whatsapp_number": "+201001234567",
				"rental_whatsapp_opt_in": 1,
				"rental_notify_language": "fr",
			},
		)
		self.assertEqual(whatsapp.preferences(doc.customer), ("fr", set()))
		with patch.object(whatsapp.CloudApiAdapter, "_post", return_value={}) as post:
			events.emit("sla_breached", doc, key="wa4")
			self.assertEqual(post.call_args.args[2]["template"]["language"]["code"], "fr")
			frappe.db.set_value("Customer", doc.customer, "rental_muted_events", "sla_breached\n")
			events.emit("sla_breached", doc, key="wa5")
		post.assert_called_once()


class TestPaymentLink(FrappeTestCase):
	def test_link_is_sent_with_opt_in_and_template(self):
		from types import SimpleNamespace
		from unittest.mock import patch

		from frappe_rental.services import payments

		frappe.set_user("Administrator")
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		settings = frappe.get_single("Rental Settings")
		settings.whatsapp_provider = "Cloud API"
		settings.whatsapp_phone_number_id = "1234"
		settings.whatsapp_token = "tok"
		settings.whatsapp_templates = "payment_link=pay_now"
		settings.save()
		self.addCleanup(frappe.db.set_single_value, "Rental Settings", "whatsapp_provider", None)
		frappe.db.set_value(
			"Customer", doc.customer, {"rental_whatsapp_number": "+201001234567", "rental_whatsapp_opt_in": 1}
		)
		booking = SimpleNamespace(name="RB-TEST", customer=doc.customer)
		started = {"payment": "RPAY-1", "payment_url": "https://pay.test/abc"}
		with (
			patch.object(payments, "start", return_value=started),
			patch.object(whatsapp.CloudApiAdapter, "_post", return_value={}) as post,
		):
			out = whatsapp.send_payment_link(booking)
			self.assertTrue(out["sent"])
			texts = [p["text"] for p in post.call_args.args[2]["template"]["components"][0]["parameters"]]
			self.assertEqual(texts[1:], ["RB-TEST", "https://pay.test/abc"])
			frappe.db.set_value("Customer", doc.customer, "rental_whatsapp_opt_in", 0)
			again = whatsapp.send_payment_link(booking)
		self.assertEqual((again["sent"], again["payment_url"]), (False, "https://pay.test/abc"))
