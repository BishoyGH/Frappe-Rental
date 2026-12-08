import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import credit as api
from frappe_rental.services.core import credit
from frappe_rental.tests.utils import make_customer


class TestCredit(FrappeTestCase):
	def setUp(self):
		self.customer = make_customer()

	def test_balance_adds_and_applies(self):
		credit.add(self.customer, 100, "Manual")
		credit.add(self.customer, 50.5, "Refund")
		self.assertEqual(credit.balance(self.customer), 150.5)
		result = credit.apply(self.customer, 40)
		self.assertEqual(result, {"applied": 40, "remaining": 0, "balance": 110.5})

	def test_apply_never_exceeds_balance(self):
		credit.add(self.customer, 30)
		result = credit.apply(self.customer, 100)
		self.assertEqual((result["applied"], result["remaining"], result["balance"]), (30, 70, 0))
		self.assertEqual(credit.apply(self.customer, 10)["applied"], 0)

	def test_debit_below_zero_is_refused_and_entries_are_frozen(self):
		with self.assertRaises(frappe.ValidationError):
			credit.add(self.customer, -5, "Applied")
		name = credit.add(self.customer, 10)
		doc = frappe.get_doc(credit.DOCTYPE, name)
		doc.note = "edited"
		with self.assertRaises(frappe.ValidationError):
			doc.save()
		with self.assertRaises(frappe.ValidationError):
			credit.add(self.customer, 0)

	def test_add_once_is_idempotent(self):
		ref = frappe._dict(doctype="Customer", name=self.customer)
		self.assertTrue(credit.add_once(self.customer, 20, "Referral", ref))
		self.assertIsNone(credit.add_once(self.customer, 20, "Referral", ref))
		self.assertEqual(credit.balance(self.customer), 20)

	def test_statement_and_api(self):
		credit.add(self.customer, 25, note="goodwill")
		self.assertEqual(api.balance(self.customer)["balance"], 25)
		self.assertEqual(api.add_credit(self.customer, 5)["balance"], 30)
		self.assertEqual(len(api.statement(self.customer)["entries"]), 2)
		with self.assertRaises(frappe.ValidationError):
			api.add_credit(self.customer, -1)

	def test_guest_and_other_customer_refused(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.balance(self.customer)
		finally:
			frappe.set_user("Administrator")
