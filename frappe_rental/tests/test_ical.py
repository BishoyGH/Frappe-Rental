"""iCal export and import (F141)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from frappe_rental.api import ical as api
from frappe_rental.services.core import availability, ical
from frappe_rental.tests import test_allocations as t42
from frappe_rental.tests import test_erpnext_sync as t16


def ics(*events):
	body = "".join(
		f"BEGIN:VEVENT\r\nUID:{uid}\r\nDTSTART{';VALUE=DATE' if len(s) == 8 else ''}:{s}\r\nDTEND{';VALUE=DATE' if len(e) == 8 else ''}:{e}\r\nEND:VEVENT\r\n"
		for uid, s, e in events
	)
	return f"BEGIN:VCALENDAR\r\nVERSION:2.0\r\n{body}END:VCALENDAR\r\n"


class TestIcal(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	unit = t42.TestAllocations.unit

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def day(self, n):
		return add_days(now_datetime(), n).strftime("%Y%m%d")

	def test_parse_handles_folding_dates_and_bad_events(self):
		text = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:a-very-\r\n long-uid\r\nDTSTART;VALUE=DATE:20300101\r\nDTEND;VALUE=DATE:20300103\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:bad\r\nDTSTART:nonsense\r\nDTEND:20300103T100000Z\r\nEND:VEVENT\r\nEND:VCALENDAR"
		events = ical.parse(text)
		self.assertEqual([e["uid"] for e in events], ["a-very-long-uid"])
		self.assertEqual(str(events[0]["end"])[:10], "2030-01-03")

	def test_import_is_idempotent_removes_vanished_and_reports_conflicts(self):
		unit = self.unit()
		first = ics(("ev-1", self.day(10), self.day(12)), ("ev-2", self.day(20), self.day(22)))
		out = ical.sync(unit, first)
		self.assertEqual(sorted(out["added"]), ["ev-1", "ev-2"])
		self.assertFalse(
			availability.is_available(
				unit,
				f"{add_days(now_datetime(), 10):%Y-%m-%d} 12:00:00",
				f"{add_days(now_datetime(), 11):%Y-%m-%d} 12:00:00",
			)
		)
		self.assertEqual(ical.sync(unit, first), {"added": [], "removed": [], "conflicts": []})
		out = ical.sync(unit, ics(("ev-2", self.day(20), self.day(22))))
		self.assertEqual(out["removed"], ["ev-1"])
		self.assertTrue(
			availability.is_available(
				unit,
				f"{add_days(now_datetime(), 10):%Y-%m-%d} 12:00:00",
				f"{add_days(now_datetime(), 11):%Y-%m-%d} 12:00:00",
			)
		)
		# an event over an existing block is a conflict, not an error
		frappe.get_doc(
			{
				"doctype": "Rental Block",
				"rental_unit": unit,
				"reason": "Other",
				"from_datetime": f"{add_days(now_datetime(), 30):%Y-%m-%d} 00:00:00",
				"to_datetime": f"{add_days(now_datetime(), 33):%Y-%m-%d} 00:00:00",
			}
		).insert()
		out = ical.sync(unit, ics(("ev-2", self.day(20), self.day(22)), ("ev-3", self.day(31), self.day(32))))
		self.assertEqual([c["uid"] for c in out["conflicts"]], ["ev-3"])

	def test_export_feed_needs_the_token_and_skips_imported_blocks(self):
		unit = self.unit()
		token = ical.ensure_token(unit)
		self.assertEqual(ical.ensure_token(unit), token)
		ical.sync(unit, ics(("imp-1", self.day(5), self.day(6))))
		frappe.get_doc(
			{
				"doctype": "Rental Block",
				"rental_unit": unit,
				"reason": "Maintenance",
				"from_datetime": f"{add_days(now_datetime(), 40):%Y-%m-%d} 00:00:00",
				"to_datetime": f"{add_days(now_datetime(), 41):%Y-%m-%d} 00:00:00",
			}
		).insert()
		text = ical.feed(unit, token)
		self.assertEqual(text.count("BEGIN:VEVENT"), 1)  # only the native block
		self.assertNotIn("imp-1", text)
		self.assertNotIn("Maintenance", text)  # no internal detail leaks
		for bad in ("", "nope", token[:-1]):
			with self.subTest(bad), self.assertRaises(frappe.DoesNotExistError):
				ical.feed(unit, bad)
		with self.assertRaises(frappe.DoesNotExistError):
			ical.feed("No such unit", token)

	def test_fetch_validates_the_url_and_permissions(self):
		unit = self.unit()
		frappe.db.set_value("Rental Unit", unit, "ical_import_url", "http://insecure.example.com/x.ics")
		with self.assertRaises(frappe.ValidationError):
			ical.sync(unit)
		frappe.db.set_value("Rental Unit", unit, "ical_import_url", "https://example.com/x.ics")
		with patch.object(ical, "fetch", return_value=ics(("u1", self.day(3), self.day(4)))):
			self.assertEqual(ical.sync_all() >= 1, True)
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api.enable_export(unit)
			with self.assertRaises(frappe.PermissionError):
				api.import_now(unit)
		finally:
			frappe.set_user("Administrator")
