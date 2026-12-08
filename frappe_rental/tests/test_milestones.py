"""Contract milestones and reminders (F235)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.services.contracts import milestones
from frappe_rental.tests.test_contract_views import active


class TestMilestones(FrappeTestCase):
	def test_reminds_once_inside_window_and_skips_done(self):
		frappe.set_user("Administrator")
		doc = active()
		today = nowdate()
		doc.append("milestones", {"due_date": add_days(today, 10), "title": "Insurance", "reminder_days": 7})
		doc.append("milestones", {"due_date": add_days(today, 5), "title": "Review", "reminder_days": 7})
		doc.append(
			"milestones", {"due_date": add_days(today, 1), "title": "Keys", "reminder_days": 7, "done": 1}
		)
		doc.save()
		first = milestones.run(today)
		self.assertEqual(len(first), 1)
		doc.reload()
		by_title = {r.title: r for r in doc.milestones}
		self.assertEqual(first[0], by_title["Review"].name)
		self.assertTrue(by_title["Review"].reminded_on)
		self.assertFalse(by_title["Insurance"].reminded_on)
		self.assertEqual(milestones.run(today), [])  # already reminded
		self.assertEqual(milestones.run(add_days(today, 3)), [by_title["Insurance"].name])
		log = frappe.get_all(
			"Rental Event Log",
			filters={"event": "contract_milestone", "reference_name": doc.name},
			fields=["payload"],
		)
		self.assertEqual(len(log), 2)
