"""Per-customer language while rental events are sent (F199)."""

from contextlib import contextmanager
from unittest import mock

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import customer_language
from frappe_rental.services.operations import events
from frappe_rental.tests.utils import make_customer


class TestCustomerLanguage(FrappeTestCase):
	def test_language_switches_and_restores(self):
		customer = make_customer()
		frappe.db.set_value("Customer", customer, "language", "")
		self.assertIsNone(customer_language.language_for(customer))
		frappe.db.set_value("Customer", customer, "language", "ar")
		frappe.db.set_value("Language", "ar", "enabled", 1)
		before = frappe.local.lang
		with customer_language.using(customer) as lang:
			self.assertEqual((lang, frappe.local.lang), ("ar", "ar"))
		self.assertEqual(frappe.local.lang, before)
		with self.assertRaises(RuntimeError), customer_language.using(customer):
			raise RuntimeError
		self.assertEqual(frappe.local.lang, before)

	def test_disabled_or_missing_language_keeps_current(self):
		customer = make_customer()
		frappe.db.set_value("Customer", customer, "language", "ar")
		frappe.db.set_value("Language", "ar", "enabled", 0)
		self.assertIsNone(customer_language.language_for(customer))
		self.assertIsNone(customer_language.language_for(None))

	def test_events_render_customer_messages_in_their_language(self):
		customer = make_customer()
		frappe.db.set_value("Customer", customer, "language", "ar")
		frappe.db.set_value("Language", "ar", "enabled", 1)
		seen = {}
		real_using = customer_language.using

		@contextmanager
		def spy(cust):
			with real_using(cust):
				seen["lang"] = frappe.local.lang  # the language the event log row is inserted in
				yield

		with (
			mock.patch("frappe_rental.services.core.customer_language.using", spy),
			mock.patch(
				"frappe_rental.services.core.staff_alerts.dispatch",
				lambda log: seen.update(staff=frappe.local.lang),
			),
		):
			doc = frappe._dict(doctype="Customer", name=customer, customer=customer, status=None)
			self.assertTrue(events.emit("contract_notice", doc, key="f199"))
		self.assertEqual(seen["lang"], "ar")
		self.assertNotEqual(seen["staff"], "ar")  # staff messages keep the staff language
