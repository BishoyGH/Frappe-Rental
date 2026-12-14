"""The staff app API (R6): booking in three steps, orders, handover, inbox, reports hub."""

import frappe

from frappe_rental import api
from frappe_rental.services.billing import billable_events
from frappe_rental.tests.order_fixtures import OrderCase

Y = 2031


class TestApi(OrderCase):
	def setUp(self):
		self.rtype = self.make_type()
		self.item, self.units = self.make_item(self.rtype, self.make_card())
		self.start, self.end = f"{Y}-03-01 09:00:00", f"{Y}-03-04 09:00:00"

	def book(self, mode="confirm", **kw):
		return api.book(
			self.customer, self.rtype, self.start, self.end, rental_item=self.item, mode=mode, **kw
		)

	def test_three_step_flow(self):
		found = api.availability(self.start, self.end, rental_type=self.rtype)
		self.assertEqual([r["rental_unit"] for r in found], self.units)
		result = self.book()
		self.assertEqual(result["status"], "Confirmed")
		self.assertTrue(result["grand_total"])
		self.assertFalse(api.availability(self.start, self.end, rental_type=self.rtype))
		self.assertIn(result["name"], [o["name"] for o in api.orders(status="Confirmed")])
		self.assertEqual(api.order(result["name"])["lines"][0]["rental_item"], self.item)

	def test_draft_and_hold(self):
		self.assertEqual(self.book("draft")["status"], "Draft")
		self.assertEqual(self.book("hold")["status"], "Hold")

	def test_bad_mode_and_missing_fields(self):
		with self.assertRaises(frappe.ValidationError):
			self.book("nonsense")
		with self.assertRaises(frappe.ValidationError):
			api.book(self.customer, self.rtype, self.start, self.end)

	def test_order_actions(self):
		name = self.book("draft")["name"]
		with self.assertRaises(frappe.ValidationError):
			api.order_action(name, "delete")
		self.assertEqual(api.order_action(name, "confirm")["status"], "Confirmed")
		self.assertTrue(api.cancel_preview(name) is not None)
		api.order_action(name, "cancel")
		self.assertEqual(frappe.db.get_value("Rental Order", name, "status"), "Cancelled")

	def test_today_calendar_and_free_days(self):
		name = self.book()["name"]
		cal = api.calendar(self.start, self.end)
		self.assertIn(name, [o["name"] for o in cal])
		self.assertIn("unfilled", api.today())
		days = api.free_days(Y, 3, rental_item=self.item)
		self.assertEqual(days[f"{Y}-03-02"]["busy"], 1)

	def test_handover_out_and_back(self):
		name = self.book()["name"]
		form = api.handover_form(name, "Check-out")
		self.assertEqual(form["units"][0]["rental_unit"], self.units[0])
		out = api.handover(name, "Check-out", [{"rental_unit": self.units[0]}], signed_by="Ann")
		self.assertEqual(out["status"], "Done")
		self.assertEqual(frappe.db.get_value("Rental Order", name, "status"), "Active")
		self.assertTrue(api.handover_form(name, "Return")["units"])
		api.handover(name, "Return", [{"rental_unit": self.units[0]}])
		self.assertEqual(len(api.order(name)["handovers"]), 2)

	def test_inbox_charge_approval(self):
		name = self.book()["name"]
		event = billable_events.add(name, "Damage", 25, "Scratch", approved=0)
		items = api.inbox()
		self.assertIn(event, [c["name"] for c in items["charges"]])
		api.inbox_decide("charge", event, 1)
		self.assertEqual(frappe.db.get_value("Rental Billable Event", event, "approved"), 1)
		with self.assertRaises(frappe.ValidationError):
			api.inbox_decide("other", event)

	def test_inbox_unfilled_and_hub(self):
		from frappe_rental.services.orders import lines

		order = self.make_order(
			self.rtype, f"{Y}-04-01 09:00:00", f"{Y}-04-05 09:00:00", lines=[{"rental_item": self.item}]
		)
		order.confirm()
		lines.add_request(order, kind="Extra", rental_item=self.item)
		self.assertTrue(api.inbox()["unfilled"])
		hub = api.reports_hub()
		self.assertIn("active_orders", hub["cards"])
		self.assertIn("items", api.catalogue(self.item[:4]))
		self.assertIsInstance(api.visits(), list)

	def test_permission_denied_for_guest(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.today()
		finally:
			frappe.set_user("Administrator")

	def test_search_link(self):
		self.assertTrue(api.search_link("Rental Item", self.item[:4]))
		with self.assertRaises(frappe.PermissionError):
			api.search_link("User", "a")
