"""Staff schedule against handover load (F155)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, random_string

from frappe_rental.services.operations import hr_load
from frappe_rental.tests import test_erpnext_sync as t16

DAY = "2031-03-10"


class TestHrLoad(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		frappe.db.set_single_value("Rental Settings", "handovers_per_staff_per_day", 2)

	def staff(self, role="Rental Agent", **kw):
		email = f"hr{random_string(6).lower()}@example.com"
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "HR",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		).insert()
		if not frappe.db.exists("Gender", "Female"):
			frappe.get_doc({"doctype": "Gender", "gender": "Female"}).insert()
		employee = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": f"Emp{random_string(4)}",
				"gender": "Female",
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2020-01-01",
				"company": self.company,
				"user_id": user.name,
				"status": "Active",
				**kw,
			}
		).insert()
		return employee

	def bookings(self, n):
		for _i in range(n):
			item = frappe.get_doc(
				{
					"doctype": "Rental Item",
					"item_name": f"HR {random_string(6)}",
					"rental_type": "T16 Device",
					"rate_card": "T16 Card",
				}
			).insert()
			unit = frappe.get_doc(
				{"doctype": "Rental Unit", "unit_name": f"HR {random_string(6)}", "rental_item": item.name}
			).insert()
			frappe.get_doc(
				{
					"doctype": "Rental Booking",
					"customer": self.customer,
					"rental_type": "T16 Device",
					"company": self.company,
					"from_datetime": f"{DAY} 10:00",
					"to_datetime": f"{add_days(DAY, 2)} 10:00",
					"lines": [{"rental_item": item.name, "rental_unit": unit.name, "qty": 1}],
				}
			).insert().submit()

	def day(self, out, day):
		return next(d for d in out["days"] if d["date"] == str(getdate(day)))

	def test_load_against_staff(self):
		self.staff()
		self.bookings(5)  # five check-outs on DAY; at two per person that needs three
		out = hr_load.schedule_vs_load(DAY, 3)
		row = self.day(out, DAY)
		self.assertEqual((row["checkouts"], row["returns"], row["handovers"], row["needed"]), (5, 0, 5, 3))
		self.assertTrue(row["overloaded"])
		self.assertEqual(row["short"], row["needed"] - row["staff"])
		ret = self.day(out, add_days(DAY, 2))
		self.assertEqual((ret["returns"], ret["checkouts"]), (5, 0))
		self.assertFalse(self.day(out, add_days(DAY, 1))["overloaded"])  # nothing due

	def test_non_rental_users_do_not_count(self):
		before = hr_load.schedule_vs_load(DAY, 1)["staff_linked"]
		self.staff(role="Sales User")
		self.assertEqual(hr_load.schedule_vs_load(DAY, 1)["staff_linked"], before)
		self.staff(role="Rental Manager")
		self.assertEqual(hr_load.schedule_vs_load(DAY, 1)["staff_linked"], before + 1)

	def test_holiday_removes_a_person_for_that_day(self):
		holiday_list = frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": f"HR {random_string(5)}",
				"from_date": "2031-01-01",
				"to_date": "2031-12-31",
				"holidays": [{"holiday_date": DAY, "description": "Off"}],
			}
		).insert()
		emp = self.staff(holiday_list=holiday_list.name)
		out = hr_load.schedule_vs_load(DAY, 2)
		self.assertNotIn(emp.employee_name, self.day(out, DAY)["on_duty"])
		self.assertIn(emp.employee_name, self.day(out, add_days(DAY, 1))["on_duty"])

	def test_days_are_limited_and_needs_permission(self):
		self.assertEqual(len(hr_load.schedule_vs_load(DAY, 500)["days"]), hr_load.MAX_DAYS)
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				hr_load.schedule_vs_load(DAY, 1)
		finally:
			frappe.set_user("Administrator")
