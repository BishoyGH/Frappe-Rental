"""Security guarding (F275 to F283): licences, posts, roster rules, attendance, incidents, equipment."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.api import guarding as api
from frappe_rental.services.guarding import guarding
from frappe_rental.services.setup import industry_presets
from frappe_rental.tests.test_staff_alerts import staff_user, unread

DAY = "2031-03-10"


def guard(name="G", **kw):
	doc = frappe.get_doc(
		{
			"doctype": "Rental Guard",
			"guard_name": name,
			"licence_no": "L1",
			"licence_expiry": "2040-01-01",
			"training_expiry": "2040-01-01",
			"medical_expiry": "2040-01-01",
			**kw,
		}
	).insert()
	return doc.name


def post(name="TG Post", **kw):
	return frappe.get_doc(
		{"doctype": "Rental Post", "post_name": name, "day_headcount": 1, "night_headcount": 1, **kw}
	).insert()


class TestGuarding(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for dt in (
			"Rental Incident",
			"Rental Shift",
			"Rental Guard Equipment",
			"Rental Post",
			"Rental Guard",
		):
			frappe.db.delete(dt)

	def test_preset_has_the_four_service_types_with_arabic_names(self):
		for key, ar in (
			("fixed_post_guarding", "حراسة منشآت (نقطة ثابتة)"),
			("mobile_patrol_service", "دوريات حراسة متنقلة"),
			("escort_security", "مرافقة وتأمين"),
			("event_security_cover", "تأمين حفلات ومناسبات"),
		):
			preset = next(p for p in industry_presets.all_presets() if p["key"] == key)
			loc = industry_presets.localized(preset, "ar")
			self.assertEqual(loc["name"], ar)
			self.assertTrue(any("86" in c["body"] for c in loc["clause_rows"]))

	def test_expired_certificate_blocks_the_roster(self):
		p = post()
		g = guard(medical_expiry="2031-03-01")
		self.assertIn("Medical fitness", guarding.problems(g, DAY)[0])
		with self.assertRaises(frappe.ValidationError):
			guarding.add_shift(p.name, DAY, "Day", g)
		self.assertEqual(guarding.problems(g, "2031-02-01"), [])
		suspended = guard("S", status="Suspended")
		with self.assertRaises(frappe.ValidationError):
			guarding.add_shift(p.name, DAY, "Day", suspended)

	def test_no_overlap_and_a_rest_day_in_seven(self):
		p, q = post(), post("TG Post 2")
		g = guard()
		guarding.add_shift(p.name, DAY, "Day", g)
		with self.assertRaises(frappe.ValidationError):  # same hours elsewhere
			guarding.add_shift(q.name, DAY, "Day", g)
		for i in range(1, 6):
			guarding.add_shift(p.name, add_days(DAY, i), "Day", g)
		with self.assertRaises(frappe.ValidationError):  # seventh day in a row
			guarding.add_shift(p.name, add_days(DAY, 6), "Day", g)
		guarding.add_shift(p.name, add_days(DAY, 7), "Day", g)  # after a rest day
		self.assertEqual(guarding.weekly_hours(g, add_days(DAY, 5)), 72)
		self.assertEqual(guarding.overtime(add_days(DAY, 5))[0]["extra"], 24)

	def test_a_guard_cannot_work_day_and_night_back_to_back(self):
		p = post()
		g = guard()
		guarding.add_shift(p.name, DAY, "Day", g)
		with self.assertRaises(frappe.ValidationError):
			guarding.add_shift(p.name, DAY, "Night", g)  # no rest between 12 hour shifts
		guarding.add_shift(p.name, add_days(DAY, 1), "Day", g)  # 12 hours off is enough

	def test_eight_hour_posts_have_three_shifts_and_twelve_hour_posts_two(self):
		eight = post("TG8", shift_hours="8")
		twelve = post("TG12")
		guarding.add_shift(eight.name, DAY, "Evening")
		with self.assertRaises(frappe.ValidationError):
			guarding.add_shift(twelve.name, DAY, "Evening")
		start, end, hours = guarding.shift_window(eight.name, DAY, "Night")
		self.assertEqual((start.hour, hours, str(end.date())), (23, 8, "2031-03-11"))

	def test_generate_rotates_and_is_safe_to_repeat(self):
		p = post(day_headcount=2, night_headcount=1)
		names = [guard(f"G{i}") for i in range(3)]
		out = guarding.generate(p.name, DAY, 2, names)
		self.assertEqual(out, {"created": 6, "unfilled": 0})
		self.assertEqual(guarding.generate(p.name, DAY, 2, names), {"created": 0, "unfilled": 0})
		counts = [frappe.db.count("Rental Shift", {"guard": g}) for g in names]
		self.assertEqual(sorted(counts), [2, 2, 2])  # spread evenly
		only = guarding.generate(
			post("TG3", day_headcount=3, night_headcount=0).name, DAY, 1, [guard("Solo")]
		)
		self.assertEqual(only["unfilled"], 2)  # one guard, two slots left empty

	def test_replace_marks_absent_and_fills_the_slot(self):
		p = post()
		a, b = guard("A"), guard("B")
		shift = guarding.add_shift(p.name, DAY, "Day", a)
		new = guarding.replace(shift, b, "sick")
		self.assertEqual(frappe.db.get_value("Rental Shift", shift, "status"), "Absent")
		self.assertEqual(
			frappe.db.get_value("Rental Shift", new, ["guard", "replaces"], as_dict=True),
			{"guard": b, "replaces": a},
		)
		day = guarding.coverage(p.name, DAY)[0]
		self.assertEqual((day["required"], day["filled"], day["shortfall"]), (1, 1, 0))
		empty = guarding.add_shift(p.name, DAY, "Night")
		self.assertEqual(guarding.replace(empty, a), empty)  # an empty slot is simply filled
		self.assertEqual(guarding.coverage(p.name, DAY)[1]["shortfall"], 0)

	def test_attendance_late_absent_and_offline_repeat(self):
		p = post()
		g = guard()
		shift = guarding.add_shift(p.name, DAY, "Day", g)
		with self.assertRaises(frappe.ValidationError):  # far too early
			guarding.check_in(shift, "2031-03-10 04:00:00")
		out = guarding.check_in(shift, "2031-03-10 07:25:00")
		self.assertEqual((out["late_minutes"], out["late"]), (25, True))
		self.assertEqual(
			guarding.check_in(shift, "2031-03-10 09:00:00")["late_minutes"], 25
		)  # repeat is harmless
		guarding.check_out(shift, "2031-03-10 19:02:00", "Gate B checked")
		guarding.check_out(shift)
		row = frappe.db.get_value("Rental Shift", shift, ["status", "post_log"], as_dict=True)
		self.assertEqual((row.status, row.post_log), ("Done", "Gate B checked"))
		with self.assertRaises(frappe.ValidationError):
			guarding.check_out(guarding.add_shift(p.name, DAY, "Night", g))

	def test_unattended_shift_becomes_absent_once_with_an_alert(self):
		user = staff_user("Rental Manager")
		p = post()
		g = guard()
		past = nowdate()
		shift = guarding.add_shift(p.name, add_days(past, -30), "Day", g)
		self.assertEqual(guarding.mark_absent(), 1)
		self.assertEqual(frappe.db.get_value("Rental Shift", shift, "status"), "Absent")
		self.assertEqual(guarding.mark_absent(), 0)
		self.assertTrue(unread(user, shift))

	def test_licence_expiry_alert_fires_once(self):
		user = staff_user("Rental Manager")
		g = guard("Soon", licence_expiry=add_days(nowdate(), 10))
		self.assertEqual([r["what"] for r in guarding.expiring() if r["guard"] == g], ["Licence"])
		self.assertEqual(guarding.licence_alerts(), 1)
		self.assertEqual(guarding.licence_alerts(), 0)
		self.assertTrue(unread(user, g))

	def test_incident_shared_with_the_client_only_when_staff_say_so(self):
		customer = (
			frappe.db.exists("Customer", {"customer_name": "TG Client"})
			or frappe.get_doc(
				{"doctype": "Customer", "customer_name": "TG Client", "customer_type": "Individual"}
			)
			.insert()
			.name
		)
		p = post(customer=customer)
		inc = guarding.report_incident(p.name, "Gate forced", "High")
		self.assertEqual(frappe.db.get_value("Rental Incident", inc, "customer"), customer)
		self.assertEqual(guarding.client_incidents(customer), [])
		guarding.share_with_client(inc)
		rows = guarding.client_incidents(customer)
		self.assertEqual([r.description for r in rows], ["Gate forced"])
		self.assertEqual(guarding.client_incidents(customer, "NO-CONTRACT"), [])
		guarding.close_incident(inc)
		self.assertEqual(guarding.incidents("Open"), [])
		with self.assertRaises(frappe.ValidationError):
			api.report_incident(p.name, "  ")
		with self.assertRaises(frappe.ValidationError):
			api.report_incident(p.name, "x", "Huge")

	def test_equipment_issue_return_and_leaving(self):
		g = guard()
		item = guarding.issue_equipment(g, "Radio", 1, "R-7")
		with self.assertRaises(frappe.ValidationError):  # the same radio twice
			guarding.issue_equipment(guard("H"), "Radio", 1, "R-7")
		doc = frappe.get_doc("Rental Guard", g)
		doc.status = "Left"
		with self.assertRaises(frappe.ValidationError):
			doc.save()
		doc = frappe.get_doc("Rental Guard", g)
		doc.status = "Left"
		guarding.return_equipment(item, "Worn")
		guarding.return_equipment(item, "Lost")  # repeat changes nothing
		self.assertEqual(frappe.db.get_value("Rental Guard Equipment", item, "condition_back"), "Worn")
		doc.save()

	def test_api_needs_permission(self):
		shift = guarding.add_shift(post().name, DAY, "Day")
		user = staff_user("Rental Accountant")
		frappe.set_user(user)
		self.assertEqual(api.guards(), [])
		with self.assertRaises(frappe.PermissionError):
			api.save_guard({"guard_name": "X"})
		with self.assertRaises(frappe.PermissionError):
			api.check_in(shift)
		frappe.set_user("Administrator")
		g = api.save_guard({"guard_name": "Via API", "role_title": "Supervisor", "owner": "x"})
		self.assertEqual(frappe.db.get_value("Rental Guard", g, "role_title"), "Supervisor")
		self.assertEqual(api.board(DAY)["posts"][0]["post_name"], "TG Post")

	def test_phone_click_time_keeps_site_time(self):
		import datetime
		import zoneinfo

		utc = datetime.datetime(2031, 3, 10, 5, 0, tzinfo=datetime.UTC)
		got = guarding.from_epoch_ms(int(utc.timestamp() * 1000))
		want = utc.astimezone(zoneinfo.ZoneInfo(frappe.utils.get_system_timezone())).replace(tzinfo=None)
		self.assertEqual(got, want)
		self.assertIsNone(got.tzinfo)
