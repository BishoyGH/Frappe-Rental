from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import loyalty as api
from frappe_rental.services.core import credit, loyalty
from frappe_rental.services.setup import demo
from frappe_rental.tests.utils import make_customer


class TestLoyalty(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def setUp(self):
		self.customer = make_customer()
		self.settings = frappe.get_single("Rental Settings")
		self.old = {
			k: self.settings.get(k)
			for k in ("loyalty_enabled", "loyalty_points_per_unit", "loyalty_point_value")
		}
		self.set(1, 1, 0.1)

	def tearDown(self):
		for k, v in self.old.items():
			frappe.db.set_single_value("Rental Settings", k, v)

	def set(self, enabled, per_unit, value):
		frappe.db.set_single_value(
			"Rental Settings",
			{"loyalty_enabled": enabled, "loyalty_points_per_unit": per_unit, "loyalty_point_value": value},
		)

	def booking(self):
		return demo.book(
			self.customer, "Device", self.data["items"]["Device"], "2029-07-03 10:00", "2029-07-05 10:00"
		)

	def test_earn_once_per_booking(self):
		name = self.booking()
		total = frappe.db.get_value("Rental Booking", name, "grand_total")
		self.assertGreater(total, 0)
		points = loyalty.earn_for_booking(name)
		self.assertEqual(points, int(total))
		self.assertEqual(loyalty.earn_for_booking(name), 0)
		self.assertEqual(loyalty.balance(self.customer), points)

	def test_off_by_default_setting_earns_nothing(self):
		self.set(0, 1, 0.1)
		self.assertEqual(loyalty.earn_for_booking(self.booking()), 0)

	def test_redeem_turns_points_into_credit(self):
		loyalty.add(self.customer, 500, "Adjusted")
		result = loyalty.redeem(self.customer, 200)
		self.assertEqual((result["points"], result["added"], result["credit"]), (300, 20, 20))
		self.assertEqual(credit.balance(self.customer), 20)
		with self.assertRaises(frappe.ValidationError):
			loyalty.redeem(self.customer, 301)
		self.assertEqual(credit.balance(self.customer), 20)  # nothing half-done
		with self.assertRaises(frappe.ValidationError):
			loyalty.redeem(self.customer, 0)

	def test_returned_event_awards_points(self):
		name = self.booking()
		log = frappe._dict(reference_name="HO-X")
		loyalty.on_event("overdue", log)  # other events are ignored
		self.assertEqual(loyalty.balance(self.customer), 0)
		real = frappe.db.get_value

		def get_value(doctype, *args, **kwargs):  # only the handover lookup is faked
			return name if doctype == "Rental Handover" else real(doctype, *args, **kwargs)

		with patch.object(frappe.db, "get_value", get_value):
			loyalty.on_event("returned", log)
			loyalty.on_event("returned", log)  # a second return event adds nothing
		self.assertGreater(loyalty.balance(self.customer), 0)
		self.assertEqual(frappe.db.count(loyalty.DOCTYPE, {"booking": name}), 1)

	def test_api(self):
		self.assertEqual(api.adjust_points(self.customer, 50)["points"], 50)
		self.assertEqual(api.balance(self.customer)["worth"], 5)
		self.assertEqual(api.redeem_points(10, self.customer)["added"], 1)
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.balance()
		finally:
			frappe.set_user("Administrator")
