import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import payment_plan as api
from frappe_rental.services.contracts import payment_plans
from frappe_rental.services.setup import demo
from frappe_rental.tests.utils import make_customer


class TestPaymentPlans(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def booking(self, start="2029-09-03 10:00", end="2029-09-05 10:00"):
		return demo.book(make_customer(), "Device", self.data["items"]["Device"], start, end)

	def test_split_rounds_into_last_part(self):
		self.assertEqual(payment_plans.split(100, 3), [33.33, 33.33, 33.34])
		self.assertEqual(round(sum(payment_plans.split(1000.01, 7)), 2), 1000.01)
		with self.assertRaises(frappe.ValidationError):
			payment_plans.split(100, 0)

	def test_create_pay_and_complete(self):
		booking = self.booking()
		name = payment_plans.create(booking, 3, "2029-09-01", "Month", total=300)
		plan = frappe.get_doc(payment_plans.DOCTYPE, name)
		self.assertEqual(
			[str(r.due_date) for r in plan.instalments], ["2029-09-01", "2029-10-01", "2029-11-01"]
		)
		self.assertEqual(plan.balance, 300)
		payment_plans.mark_paid(name, 1, "PE-1")
		again = payment_plans.mark_paid(name, 1, "PE-OTHER")  # idempotent
		self.assertEqual((again["paid"], again["balance"], again["status"]), (100, 200, "Active"))
		payment_plans.mark_paid(name, 2)
		done = payment_plans.mark_paid(name, 3)
		self.assertEqual((done["balance"], done["status"]), (0, "Completed"))
		with self.assertRaises(frappe.ValidationError):
			payment_plans.cancel(name)

	def test_one_active_plan_and_validation(self):
		booking = self.booking("2029-09-10 10:00", "2029-09-12 10:00")
		name = payment_plans.create(booking, 2, "2029-09-01", "Week")
		with self.assertRaises(frappe.ValidationError):
			payment_plans.create(booking, 2, "2029-09-01")
		payment_plans.cancel(name)
		self.assertTrue(payment_plans.create(booking, 2, "2029-09-01"))
		plan = frappe.get_doc(payment_plans.DOCTYPE, name)
		plan.status = "Active"
		plan.total = 1
		with self.assertRaises(frappe.ValidationError):
			plan.save()  # instalments no longer add up
		with self.assertRaises(frappe.ValidationError):
			payment_plans.mark_paid(name, 9)

	def test_overdue_marks_once_and_emits_one_reminder(self):
		booking = self.booking("2029-09-15 10:00", "2029-09-17 10:00")
		name = payment_plans.create(booking, 2, "2029-09-01", "Week")
		self.assertGreaterEqual(payment_plans.mark_overdue("2029-09-05"), 1)  # other tests leave plans too
		self.assertEqual(payment_plans.mark_overdue("2029-09-06"), 0)
		plan = frappe.get_doc(payment_plans.DOCTYPE, name)
		self.assertEqual([r.status for r in plan.instalments], ["Overdue", "Due"])
		self.assertEqual(
			frappe.db.count("Rental Event Log", {"event": "payment_reminder", "reference_name": name}), 1
		)

	def test_api(self):
		booking = self.booking("2029-09-20 10:00", "2029-09-22 10:00")
		plan = api.create_plan(booking, 2, "2029-09-01")["plan"]
		self.assertEqual(api.for_booking(booking)["name"], plan)
		self.assertEqual(api.mark_instalment_paid(plan, 1)["status"], "Active")
		self.assertEqual(api.cancel_plan(plan)["status"], "Cancelled")
