"""Cleaning companies (F285 to F290)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.api import cleaning as api
from frappe_rental.services.cleaning import cleaning
from frappe_rental.tests.test_contracts import make_contract
from frappe_rental.tests.test_staff_alerts import staff_user, unread

MON = "2031-03-10"  # a Monday
END, AFTER = "2031-03-31", "2031-04-02"


class TestCleaning(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for dt in (
			"Rental Cleaning Billing",
			"Rental Cleaning Visit",
			"Rental Cleaning Site",
			"Rental Cleaning Crew",
		):
			frappe.db.delete(dt)
		self.contract = make_contract()

	def site(self, **kw):
		values = {
			"doctype": "Rental Cleaning Site",
			"site_name": "TC Tower",
			"contract": self.contract.name,
			"area_sqm": 200,
			"frequency": "Weekly",
			"weekdays": "Mon,Wed",
			"checklist": "Lobby\nStairs",
			"rate": 1000,
			"extra_visit_rate": 150,
			"deep_clean_rate": 400,
		}
		return frappe.get_doc({**values, **kw}).insert().name

	def test_site_takes_the_customer_from_the_contract_and_checks_the_pattern(self):
		s = self.site()
		self.assertEqual(frappe.db.get_value("Rental Cleaning Site", s, "customer"), self.contract.customer)
		with self.assertRaises(frappe.ValidationError):
			self.site(weekdays="")
		with self.assertRaises(frappe.ValidationError):
			self.site(frequency="Monthly", day_of_month=0)
		with self.assertRaises(frappe.ValidationError):
			self.site(billing_basis="Per square metre", area_sqm=0)

	def test_plan_weekly_monthly_daily_and_safe_to_repeat(self):
		s = self.site()
		self.assertEqual(cleaning.plan(s, MON, 14)["created"], 4)  # Mon and Wed, two weeks
		self.assertEqual(cleaning.plan(s, MON, 14)["created"], 0)
		visit = frappe.get_all(
			"Rental Cleaning Visit", filters={"site": s}, fields=["checklist", "customer"]
		)[0]
		self.assertEqual(visit.checklist, "Lobby\nStairs")
		self.assertEqual(visit.customer, self.contract.customer)
		m = self.site(site_name="TC Monthly", frequency="Monthly", day_of_month=31)
		self.assertEqual(cleaning.plan(m, "2031-02-01", 28)["created"], 1)  # the 31st falls back to the 28th
		d = self.site(site_name="TC Daily", frequency="Daily")
		self.assertEqual(cleaning.plan(d, MON, 5)["created"], 5)
		with self.assertRaises(frappe.ValidationError):
			cleaning.plan(d, MON, 500)

	def test_missed_visit_alerts_once_and_run_plans_ahead(self):
		user = staff_user("Rental Manager")
		s = self.site(frequency="Daily")
		v = cleaning.add_visit(s, add_days(nowdate(), -2))
		self.assertEqual(cleaning.mark_missed(), 1)
		self.assertEqual(cleaning.mark_missed(), 0)
		self.assertEqual(frappe.db.get_value("Rental Cleaning Visit", v, "status"), "Missed")
		self.assertTrue(unread(user, v))
		out = cleaning.run()
		self.assertEqual(out["planned"], cleaning.PLAN_AHEAD_DAYS)

	def test_visit_supplies_cost_and_machine_hours(self):
		s = self.site()
		v = cleaning.add_visit(s, MON)
		r = cleaning.complete(
			v,
			3.5,
			"ok",
			["Lobby"],
			[
				{"kind": "Supply", "item_name": "Soap", "quantity": 4, "unit_cost": 5},
				{"kind": "Machine", "item_name": "Scrubber", "quantity": 2, "unit_cost": 20},
			],
		)
		self.assertEqual(r["supplies_cost"], 60)
		self.assertEqual(cleaning.complete(v, 3.5)["status"], "Done")  # repeat is safe
		self.assertEqual(len(frappe.get_doc("Rental Cleaning Visit", v).uses), 2)

	def test_score_trend_and_low_score_complaint(self):
		user = staff_user("Rental Manager")
		s = self.site()
		good, bad, open_ = (cleaning.add_visit(s, d) for d in (MON, "2031-03-12", "2031-03-14"))
		with self.assertRaises(frappe.ValidationError):
			cleaning.score(open_, 4)  # not finished
		cleaning.complete(good, 2)
		cleaning.complete(bad, 2)
		self.assertEqual(cleaning.score(good, 5), {"score": 5, "complaint": 0})
		self.assertEqual(cleaning.score(bad, 1, "Dusty")["complaint"], 1)
		with self.assertRaises(frappe.ValidationError):
			cleaning.score(good, 9)
		self.assertTrue(unread(user, bad))
		q = [r for r in cleaning.quality(s, 400) if r.month == "2031-03"][0]
		self.assertEqual((q.avg_score, q.complaints, q.done), (3.0, 1, 2))

	def test_billing_per_site_sqm_hour_with_extras_and_credit_once(self):
		s = self.site()
		extra, deep, reg = (
			cleaning.add_visit(s, "2031-03-11", "Extra"),
			cleaning.add_visit(s, "2031-03-12", "Deep clean"),
			cleaning.add_visit(s, MON),
		)
		for v in (extra, deep, reg):
			cleaning.complete(v, 2)
		r = cleaning.compute(s, MON, END)
		self.assertEqual((r["regular"], r["extra"], r["deep"], r["net"]), (1000, 150, 400, 1550))
		out = cleaning.bill(s, "2031-03-01", END, AFTER)
		self.assertEqual(frappe.db.get_value("Rental Billable Event", out["event"], "amount"), 1550)
		self.assertTrue(cleaning.bill(s, "2031-03-01", END, AFTER)["repeat"])
		with self.assertRaises(frappe.ValidationError):
			cleaning.bill(s, "2031-04-01", "2031-04-30", "2031-04-15")
		sqm = self.site(site_name="TC Sqm", billing_basis="Per square metre", rate=5)
		self.assertEqual(cleaning.compute(sqm, MON, END)["regular"], 1000)
		hour = self.site(site_name="TC Hour", billing_basis="Per hour", rate=30)
		cleaning.complete(cleaning.add_visit(hour, MON), 4)
		self.assertEqual(cleaning.compute(hour, MON, END)["regular"], 120)
		self.assertEqual(cleaning.margin(s, MON, END)["margin"], 1550)

	def test_monthly_run_bills_last_month_once(self):
		s = self.site()
		cleaning.complete(cleaning.add_visit(s, MON), 1)
		self.assertEqual(cleaning.bill_month("2031-04-02"), 1)
		self.assertEqual(cleaning.bill_month("2031-04-02"), 0)

	def test_api_and_portal_view(self):
		s = self.site()
		self.assertEqual(api.plan(s, MON, 7)["created"], 2)
		v = api.visits(s)[0]["name"]
		api.complete_visit(v, 2, done=["Lobby"], uses=[{"item_name": "Mop", "quantity": 1, "unit_cost": 3}])
		api.score_visit(v, 4)
		self.assertEqual(len(api.overview(MON)["today"]), 1)
		self.assertEqual(api.billing_preview(s, MON, END)["net"], 1000)
		crew = api.save_crew(
			{"crew_name": "TC Crew", "supervisor": "Sami", "members": [{"member_name": "Ali"}]}
		)
		self.assertEqual(api.crews()[0]["members"][0]["member_name"], "Ali")
		api.save_site({"crew": crew}, s)
		self.assertEqual(frappe.db.get_value("Rental Cleaning Site", s, "crew"), crew)
		mine = cleaning.my_sites(self.contract.customer, self.contract.name)
		self.assertEqual(mine[0]["visits"][0]["score"], 4)
		self.assertEqual(cleaning.my_sites(self.contract.customer, "NO-CONTRACT"), [])

	def test_preset_has_the_three_cleaning_services_with_arabic_names(self):
		from frappe_rental.services.setup import industry_presets

		for key, ar in (
			("recurring_site_cleaning", "نظافة دورية للمواقع"),
			("deep_cleaning_service", "نظافة عميقة"),
			("post_construction_cleaning", "نظافة ما بعد التشطيب"),
		):
			preset = next(p for p in industry_presets.all_presets() if p["key"] == key)
			loc = industry_presets.localized(preset, "ar")
			self.assertEqual(loc["name"], ar)
			self.assertTrue(loc["clause_rows"])
