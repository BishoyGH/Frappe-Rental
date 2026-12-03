"""Quiet hours and rate limits for outbound messages (F121)."""

from datetime import datetime
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services import events, outbound, whatsapp
from frappe_rental.tests.test_contract_views import active


class TestOutbound(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		settings = frappe.get_single("Rental Settings")
		settings.whatsapp_provider = "Cloud API"
		settings.whatsapp_phone_number_id = "1234"
		settings.whatsapp_token = "tok"
		settings.whatsapp_templates = "sla_breached=sla_alert"
		settings.save()
		frappe.cache.set_value(outbound.PARKED, "[]")

	def tearDown(self):
		for field in ("whatsapp_provider", "quiet_hours_start", "quiet_hours_end", "outbound_limit_per_hour"):
			frappe.db.set_single_value("Rental Settings", field, None)
		frappe.cache.set_value(outbound.PARKED, "[]")

	def _quiet(self, start, end):
		frappe.db.set_single_value("Rental Settings", "quiet_hours_start", start)
		frappe.db.set_single_value("Rental Settings", "quiet_hours_end", end)

	def test_window_crossing_midnight(self):
		self.assertFalse(outbound.in_quiet_hours(datetime(2030, 1, 1, 23, 0)))  # not configured
		self._quiet("22:00:00", "07:00:00")
		self.assertTrue(outbound.in_quiet_hours(datetime(2030, 1, 1, 23, 0)))
		self.assertTrue(outbound.in_quiet_hours(datetime(2030, 1, 1, 6, 59)))
		self.assertFalse(outbound.in_quiet_hours(datetime(2030, 1, 1, 7, 0)))
		self.assertFalse(outbound.in_quiet_hours(datetime(2030, 1, 1, 12, 0)))

	def test_rate_limit_per_customer_per_hour(self):
		frappe.db.set_single_value("Rental Settings", "outbound_limit_per_hour", 2)
		at = datetime(2030, 1, 1, 12, 0)
		self.assertIsNone(outbound.reason_to_wait("CUST-X", at))
		outbound.record("CUST-X", at)
		outbound.record("CUST-X", at)
		self.assertEqual(outbound.reason_to_wait("CUST-X", at), "rate")
		self.assertIsNone(outbound.reason_to_wait("CUST-Y", at))
		self.assertIsNone(outbound.reason_to_wait("CUST-X", datetime(2030, 1, 1, 13, 0)))

	def test_quiet_message_is_parked_then_released(self):
		doc = active(sla_response_hours=1, sla_resolution_hours=2)
		frappe.db.set_value(
			"Customer", doc.customer, {"rental_whatsapp_number": "+201001234567", "rental_whatsapp_opt_in": 1}
		)
		with patch.object(whatsapp.CloudApiAdapter, "_post", return_value={}) as post:
			with patch.object(outbound, "in_quiet_hours", return_value=True):
				events.emit("sla_breached", doc, key="q1")
				self.assertEqual(len(outbound.parked()), 1)
				self.assertEqual(outbound.release_deferred(), 0)  # still quiet: parked again
				self.assertEqual(len(outbound.parked()), 1)
			post.assert_not_called()
			self.assertEqual(outbound.release_deferred(), 1)
		post.assert_called_once()
		self.assertEqual(outbound.parked(), [])
