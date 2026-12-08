"""Early check-in and late check-out requests (F005) and booking messages (F080)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import booking_messages as msg_api
from frappe_rental.api import time_requests as api
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests import test_portal as t37


class TestTimeRequestsAndMessages(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = ensure_setup_complete()
		create_defaults()
		cur = frappe.db.get_value("Company", company, "default_currency")
		t37.make(
			"Rental Rate Card",
			"card_name",
			"T37 Card",
			currency=cur,
			rates=[{"time_unit": "Hour", "rate": 10}],
		)
		t37.make("Rental Type", "type_name", "T37 Type", mode="Resource", time_unit="Hour", requires_hold=1)

	tearDown = t37.TestPortal.tearDown
	item = t37.TestPortal.item
	customer_booking = t37.TestPortal.customer_booking

	def test_request_approve_with_fee_bills_once(self):
		_user, name = self.customer_booking(self.item(), "2027-10-01", confirm=True)
		for bad in (
			("Early check-in", "2027-10-01 11:00"),  # not before the start
			("Early check-in", "2027-09-29 10:00"),  # more than a day
			("Late check-out", "2027-10-01 11:00"),  # not after the end
			("Sleepover", "2027-10-01 08:00"),
		):
			with self.assertRaises(frappe.ValidationError):
				api.request_time(name, *bad)
		out = api.request_time(name, "Early check-in", "2027-10-01 08:00", "Flight lands early")
		with self.assertRaises(frappe.ValidationError):  # one pending request per kind
			api.request_time(name, "Early check-in", "2027-10-01 09:00")
		self.assertEqual([r["name"] for r in api.my_time_requests(name)], [out["name"]])

		frappe.set_user("Administrator")
		self.assertIn(out["name"], [r["name"] for r in api.time_request_list()])
		with self.assertRaises(frappe.ValidationError):
			api.decide_time_request(out["name"], 0)  # declining needs a reason
		with self.assertRaises(frappe.ValidationError):
			api.decide_time_request(out["name"], 1, -5)
		self.assertEqual(api.decide_time_request(out["name"], 1, 15)["status"], "Approved")
		with self.assertRaises(frappe.ValidationError):  # a decision is final
			api.decide_time_request(out["name"], 1, 15)
		events = frappe.get_all(
			"Rental Billable Event", {"rental_booking": name, "source_name": out["name"]}, ["amount"]
		)
		self.assertEqual([e.amount for e in events], [15])

	def test_decline_and_ownership(self):
		item = self.item()
		_u, mine = self.customer_booking(item, "2027-10-02", confirm=True)
		_u2, held = self.customer_booking(item, "2027-10-03")  # a hold is not requestable
		with self.assertRaises(frappe.ValidationError):
			api.request_time(held, "Late check-out", "2027-10-03 14:00")
		_u3, other = self.customer_booking(item, "2027-10-04", confirm=True)
		with self.assertRaises(frappe.DoesNotExistError):
			api.request_time(mine, "Late check-out", "2027-10-02 14:00")
		out = api.request_time(other, "Late check-out", "2027-10-04 14:00")
		frappe.set_user("Administrator")
		self.assertEqual(
			api.decide_time_request(out["name"], 0, 0, "Next guest arrives")["status"], "Declined"
		)
		self.assertFalse(frappe.db.exists("Rental Billable Event", {"source_name": out["name"]}))
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.request_time(other, "Late check-out", "2027-10-04 14:00")
		with self.assertRaises(frappe.PermissionError):
			api.time_request_list()

	def test_message_thread_and_read_marks(self):
		frappe.db.delete("Rental Alert Rule")
		item = self.item()
		user, name = self.customer_booking(item, "2027-10-05", confirm=True)
		for bad in ("", "   "):
			with self.assertRaises(frappe.ValidationError):
				msg_api.send_my_message(name, bad)
		first = msg_api.send_my_message(name, "Can I park in front?")["name"]
		frappe.set_user("Administrator")
		self.assertEqual([m["body"] for m in msg_api.staff_messages(name)], ["Can I park in front?"])
		self.assertTrue(frappe.db.get_value("Rental Booking Message", first, "read_by_other"))
		msg_api.send_staff_message(name, "Yes, spot 4.")
		self.assertTrue(frappe.db.exists("Rental Event Log", {"event": "booking_message_received"}))
		frappe.set_user(user)
		thread = msg_api.my_messages(name)
		self.assertEqual([m["sender_type"] for m in thread], ["Customer", "Staff"])
		_u2, other = self.customer_booking(item, "2027-10-06", confirm=True)
		with self.assertRaises(frappe.DoesNotExistError):
			msg_api.my_messages(name)
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			msg_api.send_my_message(other, "hello")
		with self.assertRaises(frappe.PermissionError):
			msg_api.send_staff_message(other, "hello")
