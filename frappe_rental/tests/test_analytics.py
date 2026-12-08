"""Management analytics (F127 to F135) and unread-alert escalation (F117)."""

from datetime import timedelta

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime

from frappe_rental.api import analytics as api
from frappe_rental.services.core import staff_alerts
from frappe_rental.services.operations import analytics
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27
from frappe_rental.tests.test_staff_alerts import staff_user, unread


class TestAnalytics(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	book = t27.TestHandover.book
	handover = t27.TestHandover.handover

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		frappe.set_user("Administrator")

	def test_source_and_cancellations(self):
		booking, _unit = self.book("None", start="2031-03-01 10:00", end="2031-03-03 10:00")
		frappe.db.set_value("Rental Booking", booking.name, "source", "Partner")
		rows = {r.source: r for r in analytics.source_performance("2031-03-01", "2031-03-31")}
		self.assertEqual(rows["Partner"].confirmed, 1)
		self.assertGreater(rows["Partner"].value, 0)
		frappe.db.set_value("Rental Booking", booking.name, "status", "No Show")
		month = analytics.cancellations("2031-03-01", "2031-03-31")[0]
		self.assertEqual(month.month, "2031-03")
		self.assertEqual(month.no_show, 1)
		self.assertEqual(month.no_show_rate, 100)
		self.assertEqual(api.lost_bookings("2031-03-01", "2031-03-31")[0].bookings, 1)

	def test_damage_cost_and_deposit_aging_and_tax(self):
		booking, unit = self.book("None", start="2031-04-01 10:00", end="2031-04-03 10:00")
		self.handover(booking, "Check-out", "2031-04-01 10:00", unit=unit.name)
		back = self.handover(booking, "Return", "2031-04-03 10:00", unit=unit.name, condition="Damaged")
		name = frappe.db.get_value("Rental Damage Report", {"rental_handover": back.name})
		doc = frappe.get_doc("Rental Damage Report", name)
		doc.estimate_amount = 120
		doc.save()
		today = str(now_datetime().date())
		rows = {r["group"]: r for r in analytics.damage_cost(today, today, "rental_unit")}
		self.assertEqual(rows[unit.name].reports, 1)
		self.assertEqual(rows[unit.name].cost, 120)
		with self.assertRaises(frappe.ValidationError):
			analytics.damage_cost(today, today, "status")
		self.assertEqual([r["bucket"] for r in analytics.deposit_aging()], ["0-30", "31-60", "61-90", "90+"])
		self.assertIsInstance(analytics.tax_summary(today, today), list)

	def test_price_vs_demand_per_day(self):
		booking, _unit = self.book("None", start="2031-06-10 10:00", end="2031-06-12 10:00")
		rows = {r["date"]: r for r in analytics.price_vs_demand("2031-06-09", "2031-06-13")}
		self.assertEqual(len(rows), 5)
		self.assertEqual(rows["2031-06-09"]["booked"], 0)
		self.assertEqual(rows["2031-06-09"]["avg_price"], 0)
		for day in ("2031-06-10", "2031-06-11"):
			self.assertEqual(rows[day]["booked"], 1)
			self.assertGreater(rows[day]["occupancy_pct"], 0)
		self.assertAlmostEqual(rows["2031-06-10"]["avg_price"] * 2, booking.lines[0].amount, 1)
		self.assertEqual(rows["2031-06-12"]["booked"], 0)
		self.assertEqual(len(api.price_vs_demand("2031-06-10", "2031-06-10")), 1)
		with self.assertRaises(frappe.ValidationError):
			analytics.price_vs_demand("2031-06-10", "2031-06-01")

	def test_escalation_goes_to_managers_once(self):
		agent = staff_user("Rental Agent")
		manager = staff_user("Rental Manager")
		frappe.db.set_single_value("Rental Settings", "escalate_after_hours", 0)
		self.assertEqual(staff_alerts.escalate_unread(), 0)
		frappe.db.set_single_value("Rental Settings", "escalate_after_hours", 2)
		alert = frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": agent,
				"type": "Alert",
				"subject": "Return overdue: booking X",
				"document_type": "Rental Booking",
				"document_name": "ESC-1",
			}
		)
		alert.flags.ignore_permissions = True
		alert.insert()
		self.assertEqual(staff_alerts.escalate_unread(), 0)  # not old enough
		later = now_datetime() + timedelta(hours=3)
		self.assertGreaterEqual(staff_alerts.escalate_unread(later), 1)
		self.assertEqual(len(unread(manager, "ESC-1")), 1)
		self.assertEqual(unread(agent, "ESC-1"), ["Return overdue: booking X"])
		self.assertEqual(staff_alerts.escalate_unread(later), 0)
		frappe.db.set_single_value("Rental Settings", "escalate_after_hours", 0)


class TestStayKpis(FrappeTestCase):
	def test_kpis_and_year_over_year(self):
		k = analytics.stay_kpis("2031-05-01", "2031-05-10")
		self.assertEqual(
			set(k), {"unit_days_available", "unit_days_occupied", "occupancy_pct", "revenue", "adr", "revpar"}
		)
		with self.assertRaises(frappe.ValidationError):
			analytics.stay_kpis("2031-05-10", "2031-05-01")
		y = analytics.year_over_year("2031-05-01", "2031-05-10")
		self.assertEqual(y["current"], 0)
		self.assertIsNone(y["change_pct"])


class TestStaffPerformance(TestAnalytics):
	def test_counts_per_user(self):
		booking, unit = self.book("None", start="2031-06-01 10:00", end="2031-06-03 10:00")
		self.handover(booking, "Check-out", "2031-06-01 10:00", unit=unit.name)
		today = str(frappe.utils.now_datetime().date())
		row = next(r for r in analytics.staff_performance(today, today) if r["user"] == "Administrator")
		self.assertGreaterEqual(row["bookings"], 1)
		self.assertGreaterEqual(row["handovers"], 0)


class TestForecastAndHeatmap(TestAnalytics):
	def test_forecast_heatmap_and_repeat(self):
		booking, unit = self.book("None", start="2031-07-01 10:00", end="2031-07-03 10:00")
		days = {str(r["date"]): r for r in analytics.forecast("2031-06-30", 7)}
		self.assertEqual(len(days), 7)
		self.assertEqual(days["2031-07-01"]["units"], 1)
		self.assertEqual(days["2031-07-04"]["units"], 0)
		self.assertGreater(sum(r["revenue"] for r in days.values()), 0)
		cells = [
			r
			for r in analytics.utilisation_heatmap("2031-07-01", "2031-07-03")
			if r["rental_unit"] == unit.name
		]
		self.assertEqual(sum(c["hours"] for c in cells), 48)
		self.assertEqual({c["weekday"] for c in cells}, {1, 2, 3})  # Tue, Wed, Thu
		rep = analytics.repeat_customers("2031-07-01", "2031-07-31")
		self.assertGreaterEqual(rep["customers"], 1)
		self.assertEqual(rep["new"] + rep["repeat"], rep["customers"])
		self.assertEqual(
			api.forecast("2031-06-30", 3)[0]["date"], analytics.forecast("2031-06-30", 3)[0]["date"]
		)


class TestFunnel(FrappeTestCase):
	def test_funnel_steps(self):
		today = str(frappe.utils.now_datetime().date())
		rows = analytics.booking_funnel(today, today)
		self.assertEqual([r["step"] for r in rows], ["held", "confirmed", "cancelled"])


class TestMargin(TestAnalytics):
	def test_margin_subtracts_cleaning_maintenance_and_damage(self):
		unit = frappe.get_all("Rental Unit", pluck="name", limit=1)[0]
		for kind, cost in (("Cleaning", 20), ("Maintenance", 50), ("Cleaning", 10)):
			frappe.get_doc(
				{
					"doctype": "Rental Housekeeping Task",
					"rental_unit": unit,
					"task_type": kind,
					"status": "Done",
					"completed_on": "2031-09-10 10:00:00",
					"cost": cost,
				}
			).insert(ignore_permissions=True)  # fixture setup: tasks are normally made by the return flow
		row = next(r for r in analytics.margin("2031-09-01", "2031-09-30") if r["rental_unit"] == unit)
		self.assertEqual((row["cleaning"], row["maintenance"], row["cost"]), (30, 50, 80))
		self.assertEqual(row["margin"], row["revenue"] - 80)
		self.assertEqual(api.margin("2031-09-01", "2031-09-30")[0]["cost"], row["cost"])
		self.assertEqual(analytics.margin("2031-10-01", "2031-10-31"), [])
		with self.assertRaises(frappe.ValidationError):
			analytics.margin("2031-10-01", "2031-09-01")


class TestOwnershipCost(TestAnalytics):
	def test_total_cost_of_ownership_adds_purchase_and_running_costs(self):
		unit = frappe.get_all("Rental Unit", pluck="name", limit=1)[0]
		frappe.db.set_value("Rental Unit", unit, "purchase_cost", 1000)
		frappe.get_doc(
			{
				"doctype": "Rental Housekeeping Task",
				"rental_unit": unit,
				"task_type": "Maintenance",
				"status": "Done",
				"completed_on": "2031-11-10 10:00:00",
				"cost": 75,
			}
		).insert(ignore_permissions=True)  # fixture setup: tasks are normally made by the return flow
		out = api.unit_cost_of_ownership(unit)
		self.assertEqual((out["purchase_cost"], out["maintenance"]), (1000, 75))
		self.assertEqual(out["total_cost"], 1075 + out["cleaning"] + out["damage"])
		self.assertEqual(out["net"], out["revenue"] - out["total_cost"])
		with self.assertRaises(frappe.ValidationError):
			api.unit_cost_of_ownership("no-such-unit")
