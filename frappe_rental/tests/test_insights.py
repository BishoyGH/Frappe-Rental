"""Contract insights (F240, F249) and the weekly digest (F250)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.services.operations import digest
from frappe_rental.tests.test_staff_alerts import staff_user


class TestInsights(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def test_weekly_digest_goes_to_managers_on_mondays_only(self):
		manager = staff_user("Rental Manager")
		frappe.db.set_single_value("Rental Settings", "daily_digest", 1)
		monday = next(
			d
			for d in (nowdate(), *(add_days(nowdate(), i) for i in range(1, 8)))
			if frappe.utils.getdate(d).weekday() == 0
		)
		tuesday = add_days(monday, 1)
		data = digest.weekly(monday)
		self.assertEqual(set(data["this_week"]), {"bookings", "cancelled", "damage_reports", "handovers"})
		with patch.object(frappe, "sendmail") as mail:
			self.assertEqual(digest.send_weekly(tuesday), 0)
			sent = digest.send_weekly(monday)
		self.assertGreaterEqual(sent, 1)
		self.assertIn(manager, mail.call_args.kwargs["recipients"])
		self.assertIn("Bookings", mail.call_args.kwargs["message"])
		frappe.db.set_single_value("Rental Settings", "daily_digest", 0)
		self.assertEqual(digest.send_weekly(monday), 0)
