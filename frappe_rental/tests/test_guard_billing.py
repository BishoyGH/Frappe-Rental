"""Guard billing (F280) and minimum coverage with shortfall credit (F281)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import guarding as api
from frappe_rental.services.guarding import guard_billing, guarding
from frappe_rental.tests.test_contracts import make_contract
from frappe_rental.tests.test_guarding import guard, post

START, END, TODAY = "2031-03-10", "2031-03-11", "2031-03-20"


def worked(p, day, stype, g, **kw):
	name = guarding.add_shift(p, day, stype, g)
	frappe.db.set_value("Rental Shift", name, {"status": "Done", **kw})
	return name


class TestGuardBilling(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for dt in ("Rental Post Billing", "Rental Shift", "Rental Post", "Rental Guard"):
			frappe.db.delete(dt)
		frappe.db.delete("Rental Billable Event", {"description": ["like", "Guarding TG%"]})
		self.contract = make_contract().name

	def post(self, **kw):
		values = {
			"contract": self.contract,
			"rate": 100,
			"night_premium_percent": 50,
			"shortfall_credit_percent": 100,
		}
		return post("TG Billing", **{**values, **kw}).name

	def test_per_shift_premium_and_shortfall_credit(self):
		p = self.post()
		a, b = guard("A"), guard("B")
		worked(p, "2031-03-10", "Day", a)
		worked(p, "2031-03-10", "Night", b)
		worked(p, "2031-03-11", "Day", a)  # the night of the 11th is nobody's
		r = guard_billing.compute(p, START, END, TODAY)
		self.assertEqual((r["shifts"], r["base"], r["premium"]), (3, 300, 50))
		self.assertEqual((r["shortfall_shifts"], r["credit"], r["net"]), (1, 150, 200))
		out = guard_billing.bill(p, START, END, TODAY)
		self.assertEqual(frappe.db.get_value("Rental Billable Event", out["event"], "amount"), 200)
		again = guard_billing.bill(p, START, END, TODAY)
		self.assertTrue(again["repeat"])
		self.assertEqual(again["event"], out["event"])
		self.assertEqual(len(guard_billing.periods(p)), 1)

	def test_night_rate_overrides_the_premium(self):
		p = self.post(night_rate=180)
		worked(p, "2031-03-10", "Night", guard("A"))
		self.assertEqual(guard_billing.compute(p, "2031-03-10", "2031-03-10", TODAY)["premium"], 80)

	def test_holiday_premium(self):
		hl = frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": "TG Holidays",
				"from_date": "2031-01-01",
				"to_date": "2031-12-31",
				"holidays": [{"holiday_date": "2031-03-10", "description": "Feast"}],
			}
		).insert()
		self.addCleanup(frappe.delete_doc, "Holiday List", hl.name, force=True)
		p = self.post(holiday_list=hl.name, holiday_premium_percent=100)
		worked(p, "2031-03-10", "Day", guard("A"))
		worked(p, "2031-03-11", "Day", guard("A"))
		r = guard_billing.compute(p, "2031-03-10", "2031-03-11", TODAY)
		self.assertEqual(r["premium"], 100)  # only the 10th is a holiday

	def test_per_hour_and_overtime(self):
		p = self.post(
			billing_basis="Per hour", rate=10, overtime_premium_percent=50, shortfall_credit_percent=0
		)
		g = guard("A")
		for day in range(10, 15):  # Monday the 10th to Friday: 5 x 12 hours
			worked(p, f"2031-03-{day}", "Day", g)
		r = guard_billing.compute(p, "2031-03-10", "2031-03-14", TODAY)
		self.assertEqual(r["base"], 600)
		self.assertEqual(r["overtime"], 60)  # 12 hours above 48 at 10 x 50%
		self.assertEqual(r["net"], 660)

	def test_credit_larger_than_charge_queues_nothing(self):
		p = self.post()
		out = guard_billing.bill(p, START, END, TODAY)  # nobody worked, everything is short
		self.assertIsNone(out["event"])
		self.assertEqual(out["shortfall_shifts"], 4)
		self.assertEqual(frappe.db.get_value("Rental Post Billing", out["name"], "net_amount"), 0)

	def test_guards_before_the_post_existed_are_not_counted_and_open_period_refused(self):
		p = self.post()
		self.assertEqual(guard_billing.compute(p, "2020-01-01", "2020-01-05", TODAY)["shortfall_shifts"], 0)
		with self.assertRaises(frappe.ValidationError):
			guard_billing.bill(p, START, END, END)

	def test_needs_contract_and_rate(self):
		p = post("TG NoRate", contract=self.contract).name
		with self.assertRaises(frappe.ValidationError):
			guard_billing.bill(p, START, END, TODAY)
		self.assertEqual(guard_billing.run("2031-04-02"), 0)

	def test_monthly_run_and_api(self):
		p = self.post()
		worked(p, "2031-03-10", "Day", guard("A"))
		self.assertEqual(guard_billing.run("2031-04-02"), 1)
		self.assertEqual(guard_billing.run("2031-04-02"), 0)
		self.assertEqual(api.billing_history(p)[0]["period_start"].isoformat(), "2031-03-01")
		self.assertEqual(api.billing_preview(p, "2031-03-10", "2031-03-10")["shifts"], 1)
