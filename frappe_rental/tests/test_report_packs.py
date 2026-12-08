"""Report packs (F284, F291 to F294)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.api import report_packs as api
from frappe_rental.services.operations import report_packs
from frappe_rental.services.setup import industry_presets
from frappe_rental.tests.test_guarding import guard, post
from frappe_rental.tests.test_staff_alerts import staff_user

TODAY = nowdate()  # refreshed in setUp: at import time the site timezone is not set yet


class TestReportPacks(FrappeTestCase):
	def setUp(self):
		global TODAY
		TODAY = nowdate()
		frappe.set_user("Administrator")
		for dt in ("Rental Incident", "Rental Shift", "Rental Post", "Rental Guard"):
			frappe.db.delete(dt)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_every_report_and_card_belongs_to_a_known_pack_and_names_a_doctype(self):
		known = {"core", *report_packs.GROUPS, *report_packs.SPECIAL}
		for r in [*report_packs.REPORTS.values(), *report_packs.KPIS.values()]:
			self.assertIn(r["pack"], known, r["key"])
			self.assertTrue(frappe.db.exists("DocType", r["doctype"]), r["key"])
		for pack in report_packs.GROUPS:
			names = {r["key"].split(".")[1] for r in report_packs.REPORTS.values() if r["pack"] == pack}
			self.assertTrue({"revenue", "receivables", "overdue", "customers", "utilisation"} <= names, pack)
			self.assertGreaterEqual(sum(1 for k in report_packs.KPIS.values() if k["pack"] == pack), 4, pack)

	def test_every_enabled_report_runs_and_exports(self):
		for p in ("guarding", "cleaning", "machines"):
			frappe.db.delete("Rental Post") if p == "guarding" else None
		post("TRP Post")  # switches the guarding pack on
		enabled = report_packs.enabled_packs()
		self.assertIn("core", enabled)
		self.assertIn("guarding", enabled)
		for key, r in report_packs.REPORTS.items():
			if r["pack"] not in enabled:
				continue
			res = report_packs.run(key, add_days(TODAY, -5), TODAY)
			self.assertEqual([c["key"] for c in res["columns"]], [c["key"] for c in r["columns"]], key)
			self.assertIsInstance(res["rows"], list, key)
			self.assertIn(res["columns"][0]["label"], report_packs.export_csv(key, TODAY, TODAY), key)
		for pack in enabled:
			self.assertTrue(report_packs.cards(pack) is not None)

	def test_install_switches_a_pack_on_and_uninstall_hides_it(self):
		report_packs_before = set(report_packs.enabled_packs())
		keys = ["car_rental"]
		was_installed = "car_rental" in industry_presets.installed_by_key()
		industry_presets.install(keys)
		frappe.db.commit()  # DDL in the install breaks rollback
		try:
			self.assertIn("vehicles", report_packs.enabled_packs())
			self.assertIn(
				"vehicles.utilisation", [r["key"] for p in report_packs.catalogue() for r in p["reports"]]
			)
			res = report_packs.run("vehicles.revenue", add_days(TODAY, -3), TODAY)
			self.assertEqual(res["rows"], [])
		finally:
			if not was_installed:
				industry_presets.uninstall(keys)
				frappe.db.commit()
		if not was_installed and "vehicles" not in report_packs_before:
			self.assertNotIn("vehicles", report_packs.enabled_packs())
			with self.assertRaises(frappe.ValidationError):
				report_packs.run("vehicles.revenue")

	def test_guarding_reports_show_shortfall_incidents_and_expiring_licences(self):
		p = post("TRP Tower")
		g = guard("TRP Guard", licence_expiry=add_days(TODAY, 10))
		frappe.get_doc(
			{
				"doctype": "Rental Incident",
				"post": p.name,
				"guard": g,
				"occurred_at": f"{TODAY} 10:00:00",
				"severity": "High",
				"description": "Gate left open",
			}
		).insert()
		cov = report_packs.run("guarding.coverage", TODAY, TODAY)["rows"]
		row = next(r for r in cov if r["post"] == "TRP Tower")
		self.assertEqual((row["required"], row["filled"], row["shortfall"]), (2, 0, 2))
		inc = report_packs.run("guarding.incidents", TODAY, TODAY)["rows"]
		self.assertEqual(next(r for r in inc if r["post"] == "TRP Tower")["serious"], 1)
		self.assertIn("TRP Guard", [r["guard"] for r in report_packs.run("guarding.licences")["rows"]])
		values = {c["key"]: c["value"] for c in report_packs.cards("guarding")}
		self.assertEqual(values["guarding.filled_today"], "0 / 2")
		self.assertGreaterEqual(values["guarding.open_incidents"], 1)

	def test_machine_utilisation_lists_metered_units(self):
		from frappe_rental.services.machines import metering

		unit = frappe.get_all(
			"Rental Unit", filters={"is_group": 0, "status": ["!=", "Retired"]}, pluck="name", limit=1
		)
		if not unit:
			self.skipTest("no unit on this site")
		metering.create_meter(unit[0], "Hours", "h", 0, 0, 0, "TRP meter")
		rows = report_packs.run("machines.utilisation", TODAY, TODAY)["rows"]
		self.assertIn(unit[0], [r["unit"] for r in rows])

	def test_period_checks(self):
		with self.assertRaises(frappe.ValidationError):
			report_packs.run("core.revenue", TODAY, add_days(TODAY, -1))
		with self.assertRaises(frappe.ValidationError):
			report_packs.run("core.revenue", add_days(TODAY, -400), TODAY)
		with self.assertRaises(frappe.ValidationError):
			report_packs.run("core.nothing")

	def test_saved_period_is_per_user_and_used_by_the_api(self):
		user = staff_user("Rental Manager")
		other = staff_user("Rental Agent")
		frappe.set_user(user)
		api.save_filters("core.revenue", days=7)
		api.save_filters("core.customers", add_days(TODAY, -10), TODAY)
		saved = api.catalogue()["filters"]
		self.assertEqual(saved["core.revenue"], {"days": 7})
		res = api.run("core.revenue")
		self.assertEqual(str(res["from_date"]), add_days(TODAY, -6))
		self.assertEqual(str(res["to_date"]), TODAY)
		res = api.run("core.customers")
		self.assertEqual(str(res["from_date"]), add_days(TODAY, -10))
		frappe.set_user(other)
		self.assertEqual(api.catalogue()["filters"], {})
		frappe.set_user(user)
		self.assertNotIn("core.revenue", api.clear_filters("core.revenue"))

	def test_reports_need_read_permission_on_their_doctype(self):
		post("TRP Perm")
		self.assertIn("guarding", [p["key"] for p in report_packs.catalogue()])
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			report_packs.run("guarding.coverage")
		self.assertEqual(report_packs.catalogue(), [])
