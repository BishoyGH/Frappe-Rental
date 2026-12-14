import json

import frappe
from frappe.utils import add_to_date, now_datetime

from frappe_rental.services.operations import events
from frappe_rental.tests.order_fixtures import OrderCase

CALLS = []


def record(event, log):
	CALLS.append((event, log.reference_name))


class TestEvents(OrderCase):
	def logs(self, name, event=None):
		f = {"reference_name": name}
		if event:
			f["event"] = event
		return frappe.get_all("Rental Event Log", filters=f, pluck="event", order_by="creation asc")

	def order(self, year_days=40, confirm=True, **kw):
		rtype = self.make_type(**kw)
		item, _ = self.make_item(rtype, self.make_card())
		start = add_to_date(now_datetime(), days=year_days)
		order = self.make_order(rtype, start, add_to_date(start, days=2), [{"rental_item": item}])
		if confirm:
			order.confirm()
			order.reload()
		return order

	def test_lifecycle_events_fire_once(self):
		order = self.order()
		self.assertEqual(self.logs(order.name, "order_confirmed"), ["order_confirmed"])
		self.assertIsNone(events.emit("order_confirmed", order))
		self.assertEqual(len(self.logs(order.name, "order_confirmed")), 1)
		order.cancel_order()
		self.assertEqual(self.logs(order.name, "order_cancelled"), ["order_cancelled"])

	def test_payload_shape(self):
		order = self.order()
		log = frappe.get_doc("Rental Event Log", {"reference_name": order.name, "event": "order_confirmed"})
		p = json.loads(log.payload)
		for key in (
			"event",
			"doctype",
			"name",
			"customer",
			"status",
			"start_datetime",
			"end_datetime",
			"grand_total",
			"items",
		):
			self.assertIn(key, p)
		self.assertEqual(p["status"], "Confirmed")

	def test_hold_reminder_once(self):
		order = self.order(confirm=False, requires_hold=1)
		order.hold()
		order.reload()
		self.assertIn("order_held", self.logs(order.name))
		frappe.db.set_value(
			"Rental Order", order.name, "hold_expires_on", add_to_date(now_datetime(), minutes=5)
		)
		self.assertGreaterEqual(events.remind_expiring_holds(), 1)
		events.remind_expiring_holds()
		self.assertEqual(self.logs(order.name, "hold_expiring"), ["hold_expiring"])

	def test_handler_hook_and_unknown_event(self):
		CALLS.clear()
		original = frappe.get_hooks

		def hooks(name=None, *a, **kw):
			if name == "rental_event_handlers":
				return ["frappe_rental.tests.test_events.record"]
			return original(name, *a, **kw)

		frappe.get_hooks = hooks
		try:
			order = self.order()
		finally:
			frappe.get_hooks = original
		self.assertIn(("order_confirmed", order.name), CALLS)
		with self.assertRaises(frappe.ValidationError):
			events.emit("nope", order)

	def test_notification_templates(self):
		events.install_notifications()
		events.install_notifications()
		n = frappe.get_doc("Notification", "Rental: order confirmed")
		self.assertEqual(n.document_type, "Rental Event Log")
		self.assertEqual(n.enabled, 0)
