"""Card pre-authorisation holds (F055), with a test double instead of the provider."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.services import card_holds
from frappe_rental.tests import test_erpnext_sync as t16


class FakeHolds(card_holds.StripeHoldAdapter):
	calls = []
	decline = False

	def _post(self, path, data):
		FakeHolds.calls.append((path, data))
		if path == "/payment_intents":
			return {
				"id": "pi_test_1",
				"status": "requires_action" if FakeHolds.decline else "requires_capture",
			}
		return {"status": "ok"}


class TestCardHolds(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		if not frappe.db.exists("Rental Deposit Rule", "T36 Fixed"):
			frappe.get_doc(
				{
					"doctype": "Rental Deposit Rule",
					"rule_name": "T36 Fixed",
					"deposit_type": "Fixed",
					"amount": 200,
					"refundable": 1,
				}
			).insert()
		frappe.db.set_value("Rental Type", "T16 Device", "deposit_rule", "T36 Fixed")
		settings = frappe.get_single("Rental Settings")
		settings.payment_provider = "Stripe"
		settings.payment_account = frappe.get_cached_value("Company", cls.company, "default_cash_account")
		settings.stripe_secret_key = "sk_test_f055"
		settings.save()
		cls.patcher = patch.dict(card_holds.HOLD_PROVIDERS, {"Stripe": FakeHolds})
		cls.patcher.start()

	@classmethod
	def tearDownClass(cls):
		cls.patcher.stop()
		frappe.db.set_value("Rental Type", "T16 Device", "deposit_rule", None)
		frappe.db.set_single_value("Rental Settings", "payment_provider", None)
		super().tearDownClass()

	def test_hold_capture_and_release(self):
		FakeHolds.decline = False
		doc = self.booking(taxes=False, submit=False)
		self.assertEqual(flt(doc.deposit_required), 200)
		hold = card_holds.authorize(doc, "pm_card_test")
		path, data = FakeHolds.calls[-1]
		self.assertEqual(
			(path, data["capture_method"], data["amount"]), ("/payment_intents", "manual", 20000)
		)
		with self.assertRaises(frappe.ValidationError):
			card_holds.capture(hold, 250)
		voucher = card_holds.capture(hold, 150)
		self.assertTrue(voucher)
		self.assertEqual(card_holds.capture(hold), voucher)  # second call changes nothing
		self.assertEqual(FakeHolds.calls[-1][1]["amount_to_capture"], 15000)
		self.assertEqual(frappe.db.get_value("Rental Card Hold", hold, "status"), "Captured")
		doc.reload()
		self.assertEqual(flt(doc.deposit_paid), 150)
		with self.assertRaises(frappe.ValidationError):
			card_holds.release(hold)

		other = card_holds.authorize(doc, "pm_card_test", 50)
		self.assertEqual(card_holds.release(other), "Released")
		self.assertEqual(card_holds.release(other), "Released")
		self.assertEqual(FakeHolds.calls[-1][0], "/payment_intents/pi_test_1/cancel")

	def test_declined_card_leaves_no_hold(self):
		FakeHolds.decline = True
		doc = self.booking(taxes=False, submit=False)
		with self.assertRaises(frappe.ValidationError):
			card_holds.authorize(doc, "pm_card_test")
		FakeHolds.decline = False
		self.assertFalse(frappe.db.exists("Rental Card Hold", {"rental_booking": doc.name}))
		with self.assertRaises(frappe.ValidationError):
			card_holds.authorize(doc, "")
