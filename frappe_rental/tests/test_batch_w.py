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
