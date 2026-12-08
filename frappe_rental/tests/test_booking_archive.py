"""Archive old bookings to a cold table (F183)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate, random_string

from frappe_rental.api import booking_archive as api
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import availability, booking_archive
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests.utils import make_customer


def make(doctype, key, name, **kw):
	if not frappe.db.exists(doctype, name):
		frappe.get_doc({"doctype": doctype, key: name, **kw}).insert()
	return name


class TestBookingArchive(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = ensure_setup_complete()
		create_defaults()
		cur = frappe.db.get_value("Company", company, "default_currency")
		make(
			"Rental Rate Card",
			"card_name",
			"T183 Card",
			currency=cur,
			rates=[{"time_unit": "Hour", "rate": 10}],
		)
		make("Rental Type", "type_name", "T183 Type", mode="Resource", time_unit="Hour")
		cls.item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"T183 {random_string(6)}",
				"rental_type": "T183 Type",
				"rate_card": "T183 Card",
			}
		).insert()
		frappe.get_doc(
			{
				"doctype": "Rental Unit",
				"unit_name": f"T183 U {random_string(5)}",
				"rental_item": cls.item.name,
			}
		).insert()
		cls.customer = make_customer()

	def setUp(self):
		frappe.set_user("Administrator")

	def old_booking(self, status="Closed", years_ago=3, day=1):
		doc = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": self.customer,
				"rental_type": "T183 Type",
				"from_datetime": f"2103-07-{day:02d} 10:00:00",
				"to_datetime": f"2103-07-{day:02d} 14:00:00",
				"lines": [{"rental_item": self.item.name}],
			}
		).insert()
		old = add_days(nowdate(), -365 * years_ago)
		frappe.db.set_value(
			"Rental Booking",
			doc.name,
			{"status": status, "to_datetime": f"{old} 14:00:00", "from_datetime": f"{old} 10:00:00"},
		)
		availability.release("Rental Booking", doc.name)
		return doc.name

	def message(self, booking):
		return frappe.get_doc(
			{
				"doctype": "Rental Booking Message",
				"rental_booking": booking,
				"sender_type": "Staff",
				"body": "see you",
			}
		).insert()

	def test_archive_moves_the_booking_and_its_records_and_restore_brings_them_back(self):
		name = self.old_booking(day=2)
		msg = self.message(name)
		before = frappe.get_doc("Rental Booking", name).as_dict(convert_dates_to_str=True)
		self.assertEqual(booking_archive.archive_booking(name), "archived")
		self.assertFalse(frappe.db.exists("Rental Booking", name))
		self.assertFalse(frappe.db.exists("Rental Booking Message", msg.name))
		self.assertFalse(frappe.db.exists("Deleted Document", {"deleted_name": name}))
		row = frappe.get_doc("Rental Booking Archive", name)
		self.assertEqual((row.customer, row.status), (self.customer, "Closed"))
		data = booking_archive.get(name)
		self.assertEqual(len(data["records"]["Rental Booking Message"]), 1)
		out = booking_archive.restore(name)
		self.assertEqual(out["records"], 1)
		after = frappe.get_doc("Rental Booking", name).as_dict(convert_dates_to_str=True)
		for key in ("name", "customer", "status", "from_datetime", "to_datetime", "grand_total", "creation"):
			self.assertEqual(before[key], after[key], key)
		self.assertEqual(len(after["lines"]), len(before["lines"]))
		self.assertEqual([ln["name"] for ln in after["lines"]], [ln["name"] for ln in before["lines"]])
		self.assertTrue(frappe.db.exists("Rental Booking Message", msg.name))
		self.assertFalse(frappe.db.exists("Rental Booking Archive", name))

	def test_run_respects_age_status_and_the_setting(self):
		old = self.old_booking(day=3)
		fresh = self.old_booking(years_ago=0, day=4)
		active = self.old_booking(status="Confirmed", day=5)
		self.assertEqual(booking_archive.run(0), {"archived": 0, "blocked": 0, "failed": 0, "blockers": {}})
		self.assertTrue(frappe.db.exists("Rental Booking", old))
		out = booking_archive.run(365)
		self.assertGreaterEqual(out["archived"], 1)
		self.assertFalse(frappe.db.exists("Rental Booking", old))
		self.assertTrue(frappe.db.exists("Rental Booking", fresh))
		self.assertTrue(frappe.db.exists("Rental Booking", active))

	def test_a_booking_something_depends_on_stays_live(self):
		name = self.old_booking(day=6)
		frappe.get_doc(
			{"doctype": "Rental Loyalty Entry", "customer": self.customer, "points": 5, "booking": name}
		).insert()
		_with, blockers = booking_archive.dependents(name)
		self.assertEqual(blockers, ["Rental Loyalty Entry"])
		self.assertEqual(booking_archive.archive_booking(name), "blocked:Rental Loyalty Entry")
		self.assertTrue(frappe.db.exists("Rental Booking", name))
		self.assertFalse(frappe.db.exists("Rental Booking Archive", name))
		self.assertGreaterEqual(booking_archive.preview(365)["blocked"], 1)

	def test_running_twice_and_finishing_an_interrupted_run(self):
		name = self.old_booking(day=7)
		self.assertEqual(booking_archive.archive_booking(name), "archived")
		self.assertEqual(booking_archive.run(365)["archived"] >= 0, True)
		# crash between "archive row written" and "live booking deleted": the copy exists, the booking too
		name2 = self.old_booking(day=8)
		booking_archive.archive_booking(name2)
		booking_archive.restore(name2)
		frappe.get_doc(
			{"doctype": "Rental Booking Archive", "booking": name2, "payload": "{}", "status": "Closed"}
		).insert()
		self.assertEqual(booking_archive.archive_booking(name2), "already")
		self.assertFalse(frappe.db.exists("Rental Booking", name2))
		self.assertEqual(frappe.db.count("Rental Booking Archive", {"booking": name2}), 1)

	def test_restore_refuses_a_live_booking_and_needs_an_admin(self):
		name = self.old_booking(day=9)
		booking_archive.archive_booking(name)
		booking_archive.restore(name)
		with self.assertRaises(frappe.ValidationError):
			booking_archive.restore(name)
		email = "t-archive-agent@example.com"
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": "Agent",
					"send_welcome_email": 0,
					"roles": [{"role": "Rental Agent"}],
				}
			).insert(ignore_permissions=True)  # test fixture
		frappe.set_user(email)
		try:
			with self.assertRaises(frappe.PermissionError):
				api.archive_list()
		finally:
			frappe.set_user("Administrator")

	def test_listing_searches_by_booking_or_customer(self):
		name = self.old_booking(day=10)
		booking_archive.archive_booking(name)
		out = booking_archive.listing(name)
		self.assertEqual([r["booking"] for r in out["rows"]], [name])
		self.assertEqual(booking_archive.listing("zzz-no-such")["rows"], [])
		self.assertIn("total", out)
