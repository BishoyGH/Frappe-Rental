"""Batch W: cash drawer (F061) and the rest of the batch's services."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.api import cash_drawer as drawer_api
from frappe_rental.services import deposits
from frappe_rental.tests import test_erpnext_sync as t16


class TestCashDrawer(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		if not frappe.db.exists("Rental Deposit Rule", "T25 Fixed"):
			frappe.get_doc(
				{
					"doctype": "Rental Deposit Rule",
					"rule_name": "T25 Fixed",
					"deposit_type": "Fixed",
					"amount": 500,
				}
			).insert()
		frappe.db.set_value("Rental Type", "T16 Device", "deposit_rule", "T25 Fixed")

	@classmethod
	def tearDownClass(cls):
		frappe.db.set_value("Rental Type", "T16 Device", "deposit_rule", None)
		super().tearDownClass()

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Cash Session", {"cashier": "Administrator"})

	def test_session_lifecycle_and_variance(self):
		with self.assertRaises(frappe.ValidationError):
			drawer_api.take_cash("Pay in", 5, note="x")  # no open drawer
		drawer_api.open_drawer(100)
		with self.assertRaises(frappe.ValidationError):  # one open drawer per cashier
			drawer_api.open_drawer(10)
		drawer_api.take_cash("Pay in", 50, note="Change from bank")
		with self.assertRaises(frappe.ValidationError):  # a note is needed
			drawer_api.take_cash("Pay out", 10)
		with self.assertRaises(frappe.ValidationError):  # cannot pay out more than the drawer holds
			drawer_api.take_cash("Pay out", 999, note="Too much")
		state = drawer_api.take_cash("Pay out", 30, note="Taxi")
		self.assertEqual(state["expected_cash"], 120)
		closed = drawer_api.close_drawer(118, "Short by 2")
		self.assertEqual((closed["status"], closed["variance"]), ("Closed", -2))
		self.assertIsNone(drawer_api.drawer()["session"])
		self.assertEqual(drawer_api.drawer()["history"][0]["variance"], -2)

	def test_counter_payments_post_to_books(self):
		doc = self.booking(taxes=False)
		deposit = deposits.request(doc)
		drawer_api.open_drawer(0)
		state = drawer_api.take_cash("Deposit", 500, doc.name)
		self.assertEqual(state["expected_cash"], 500)
		self.assertEqual(flt(frappe.db.get_value("Rental Deposit", deposit, "amount_received")), 500)
		with self.assertRaises(frappe.ValidationError):
			drawer_api.take_cash("Invoice payment", 10, doc.name)  # no invoice yet
		with self.assertRaises(frappe.ValidationError):
			drawer_api.take_cash("Deposit", 10, None)
		with self.assertRaises(frappe.ValidationError):
			drawer_api.take_cash("Bribe", 10, doc.name)
		with self.assertRaises(frappe.ValidationError):
			drawer_api.take_cash("Pay in", 0, note="x")


class TestVoiceNotes(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def test_audio_note_with_codec_parameter_is_stored_privately(self):
		import base64

		from frappe_rental.api import attachments as api

		doc = self.booking(taxes=False)
		audio = "data:audio/webm;codecs=opus;base64," + base64.b64encode(b"OggS-fake-voice").decode()
		out = api.add_file("Rental Booking", doc.name, "Voice note 1", audio)
		self.assertTrue(out["file_name"].endswith(".webm"))
		self.assertEqual(frappe.db.get_value("File", out["name"], "is_private"), 1)
		with self.assertRaises(frappe.ValidationError):
			api.add_file("Rental Booking", doc.name, "x", "data:audio/x-evil;base64,AAAA")
		# an annotated photo is a plain PNG
		png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nmarked").decode()
		self.assertTrue(
			api.add_file("Rental Booking", doc.name, "annotated", png)["file_name"].endswith(".png")
		)


class TestTechnicianJobs(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def test_jobs_list_tasks_and_visits(self):
		from frappe_rental.api import technician as api
		from frappe_rental.services import contracts, technician
		from frappe_rental.tests.test_contracts import make_contract

		frappe.set_user("Administrator")
		item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": "W Tech Item",
				"rental_type": "T16 Device",
				"rate_card": "T16 Card",
			}
		).insert()
		unit = frappe.get_doc(
			{"doctype": "Rental Unit", "unit_name": "W Tech Unit", "rental_item": item.name}
		).insert()
		mine = frappe.get_doc(
			{
				"doctype": "Rental Housekeeping Task",
				"rental_unit": unit.name,
				"task_type": "Cleaning",
				"assigned_to": "Administrator",
			}
		).insert()
		other = frappe.get_doc(
			{
				"doctype": "Rental Housekeeping Task",
				"rental_unit": unit.name,
				"task_type": "Cleaning",
				"assigned_to": "Guest",
			}
		).insert()
		jobs = api.my_jobs()
		names = {t["name"]: t for t in jobs["tasks"]}
		self.assertTrue(names[mine.name]["mine"])
		self.assertNotIn(other.name, names)  # someone else's task stays off this list

		doc = make_contract(visit_frequency="Quarterly")
		contracts.send_for_signature(doc)
		contracts.activate(doc, "Jane")
		doc.reload()
		visits = technician.due_visits(today=doc.visits[0].planned_date)
		self.assertIn(doc.visits[0].name, [v["name"] for v in visits])
		self.assertTrue(all(v["status"] in ("Planned", "Booked") for v in visits))
		later = technician.due_visits(today="2000-01-01")
		self.assertNotIn(doc.visits[0].name, [v["name"] for v in later])

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			api.my_jobs()
		frappe.set_user("Administrator")


class TestOverbooking(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		from frappe_rental.compat.erpnext import ensure_setup_complete
		from frappe_rental.tests import test_availability as t13

		ensure_setup_complete()
		t13.make_type("W Pool", identification_mode="Pooled", overbook_percent=20)
		t13.make_type("W Pool Strict", identification_mode="Pooled")
		cls.t13 = t13

	def test_pooled_capacity_grows_by_the_percentage_and_report_suggests_alternatives(self):
		from frappe_rental.services import availability as av
		from frappe_rental.services import overbooking

		item, unit = self.t13.make_unit("W Pool", quantity_available=10)
		spare = frappe.get_doc(
			{
				"doctype": "Rental Unit",
				"unit_name": "W Pool spare",
				"rental_item": item,
				"quantity_available": 10,
			}
		).insert()
		start, end = "2031-03-02 08:00", "2031-03-02 12:00"
		av.reserve_booking(self.t13.fake_booking(unit, start, end, qty=6, rental_type="W Pool", item=item))
		self.assertTrue(av.is_available(unit, start, end, qty=6, rental_type="W Pool"))  # 12 of 10 + 20%
		self.assertFalse(av.is_available(unit, start, end, qty=7, rental_type="W Pool"))
		self.assertFalse(av.is_available(unit, start, end, qty=6, rental_type="W Pool", overbook=False))
		av.reserve_booking(self.t13.fake_booking(unit, start, end, qty=6, rental_type="W Pool", item=item))

		rows = [r for r in overbooking.report(days=3650, start="2031-03-01") if r["unit"] == unit]
		self.assertEqual((rows[0]["peak"], rows[0]["excess"]), (12, 2))
		self.assertIn(spare.name, rows[0]["bookings"][0]["alternatives"])
		self.assertNotIn(unit, rows[0]["bookings"][0]["alternatives"])

		# a type without a percentage keeps the strict rule
		_, strict = self.t13.make_unit("W Pool Strict", quantity_available=10)
		av.reserve_booking(self.t13.fake_booking(strict, start, end, qty=10, rental_type="W Pool Strict"))
		self.assertFalse(av.is_available(strict, start, end, qty=1, rental_type="W Pool Strict"))
