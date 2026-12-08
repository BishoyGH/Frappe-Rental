"""Inspection templates and cleaning checklists with photo proof (F226, F228)."""

import base64

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import housekeeping as api
from frappe_rental.services.core import inspections
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_handover as t27

PNG = (
	"data:image/png;base64,"
	+ base64.b64encode(
		bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489")
	).decode()
)


class TestInspections(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	book = t27.TestHandover.book

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete(inspections.TEMPLATE)

	def template(self, rental_type, task_type="Cleaning", items=None):
		return frappe.get_doc(
			{
				"doctype": inspections.TEMPLATE,
				"template_name": f"T-{frappe.generate_hash(length=6)}",
				"rental_type": rental_type,
				"task_type": task_type,
				"items": items or [{"item": "Bed made"}, {"item": "Bathroom", "photo_required": 1}],
			}
		).insert()

	def task(self, unit, task_type="Cleaning"):
		return frappe.get_doc(
			{"doctype": inspections.TASK, "rental_unit": unit, "task_type": task_type}
		).insert()

	def test_template_copied_and_type_beats_general(self):
		_booking, unit = self.book("None")
		rtype = frappe.db.get_value(
			"Rental Item", frappe.db.get_value("Rental Unit", unit.name, "rental_item"), "rental_type"
		)
		general = self.template(None, items=[{"item": "General"}])
		specific = self.template(rtype)
		self.assertEqual(inspections.template_for(rtype, "Cleaning"), specific.name)
		self.assertEqual(inspections.template_for(None, "Cleaning"), general.name)
		task = self.task(unit.name)
		self.assertEqual([c.item for c in task.checks], ["Bed made", "Bathroom"])
		self.assertTrue(task.checks[1].photo_required)
		specific.db_set("enabled", 0)
		self.assertEqual(inspections.template_for(rtype, "Cleaning"), general.name)
		frappe.db.set_value("Rental Inspection Template", general.name, "enabled", 0)
		self.assertEqual(self.task(unit.name, "Restock").checks, [])

	def test_done_needs_answers_and_photo_proof(self):
		_booking, unit = self.book("None")
		rtype = frappe.db.get_value(
			"Rental Item", frappe.db.get_value("Rental Unit", unit.name, "rental_item"), "rental_type"
		)
		self.template(rtype)
		task = self.task(unit.name)
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(inspections.TASK, task.name).update({"status": "Done"}).save()
		bed, bath = [c.name for c in task.checks]
		out = api.record_check(task.name, bed, "Pass")
		self.assertEqual((out["done"], out["total"], out["status"]), (1, 2, "In Progress"))
		api.record_check(task.name, bath, "Fail", note="Mould")
		with self.assertRaises(frappe.ValidationError):  # photo required
			frappe.get_doc(inspections.TASK, task.name).update({"status": "Done"}).save()
		out = api.record_check(task.name, bath, "Fail", photo=PNG)
		self.assertTrue(out["checks"][1]["photo"])
		self.assertEqual(out["failed"], ["Bathroom"])
		api.complete(task.name)
		self.assertEqual(api.checklist(task.name)["status"], "Done")
		with self.assertRaises(frappe.ValidationError):
			api.record_check(task.name, bed, "Fail")

	def test_bad_input(self):
		_booking, unit = self.book("None")
		self.template(
			frappe.db.get_value(
				"Rental Item", frappe.db.get_value("Rental Unit", unit.name, "rental_item"), "rental_type"
			)
		)
		task = self.task(unit.name)
		with self.assertRaises(frappe.ValidationError):
			api.record_check(task.name, task.checks[0].name, "Maybe")
		with self.assertRaises(frappe.DoesNotExistError):
			api.record_check(task.name, "nope", "Pass")
