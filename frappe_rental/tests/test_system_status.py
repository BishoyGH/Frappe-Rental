"""Background jobs, lock monitoring and translation report (F182, F188, F192)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from frappe_rental.api import system as api
from frappe_rental.services.core import availability
from frappe_rental.services.operations import job_monitor, lock_monitor
from frappe_rental.services.setup import translations
from frappe_rental.tests.test_staff_alerts import staff_user


class TestSystemStatus(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.cache.delete(lock_monitor._key(nowdate()))

	def test_lock_monitor_counts_slow_waits_and_conflicts(self):
		lock_monitor.record_wait("U1", 5)  # fast: ignored
		self.assertEqual(lock_monitor.report(1)["totals"]["waits"], 0)
		lock_monitor.record_wait("U1", 120)
		lock_monitor.record_wait("U1", 80)
		lock_monitor.record_wait("U2", 60)
		lock_monitor.record_conflict("U2", "deadlock")
		out = api.locks(1)
		self.assertEqual(out["totals"], {"waits": 3, "deadlocks": 1, "timeouts": 0, "max_ms": 120})
		self.assertEqual(out["top_units"][0], {"unit": "U1", "count": 2})

	def test_lock_unit_is_timed(self):
		unit = frappe.db.get_value("Rental Unit", {}, "name")
		if not unit:
			self.skipTest("no unit")
		availability.lock_unit(unit)  # must not raise; a quick lock is not counted
		self.assertEqual(lock_monitor.report(1)["totals"]["deadlocks"], 0)

	def test_jobs_overview_and_retry_guard(self):
		out = api.jobs()
		self.assertTrue({"queued", "failed", "failed_jobs", "failed_scheduled"} <= set(out))
		with self.assertRaises(frappe.ValidationError):
			api.retry_job("No such job")
		other = frappe.get_all(
			"Scheduled Job Type", filters={"method": ["not like", "frappe_rental.%"]}, limit=1, pluck="name"
		)
		if other:
			with self.assertRaises(frappe.ValidationError):
				job_monitor.retry(other[0])

	def test_translation_report_and_save(self):
		self.assertIn("ar", api.translation_languages())
		out = api.translation_report("ar")
		self.assertGreater(out["total"], 100)
		self.assertEqual(out["missing_count"] >= len(out["missing"]) or out["missing_count"] == 0, True)
		sample = sorted(translations.messages() - translations.csv_translated("ar"))
		if sample:
			text = sample[0]
			api.save_translation("ar", text, "مرحبا")
			api.save_translation("ar", text, "أهلا")
			self.assertEqual(frappe.db.count("Translation", {"language": "ar", "source_text": text}), 1)
			self.assertNotIn(text, api.translation_report("ar", search=text)["missing"])
		with self.assertRaises(frappe.ValidationError):
			api.save_translation("ar", "not an app string xyz", "x")
		with self.assertRaises(frappe.ValidationError):
			api.translation_report("zz")

	def test_admin_only(self):
		frappe.set_user(staff_user("Rental Agent"))
		for call in (api.jobs, api.locks, api.translation_languages):
			with self.assertRaises(frappe.PermissionError):
				call()
