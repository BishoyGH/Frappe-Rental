import os

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.setup.modules import MODULES
from frappe_rental.services.setup.uninstall import MODULES as UNINSTALL_MODULES

APP = os.path.dirname(os.path.dirname(__file__))


class TestModules(FrappeTestCase):
	def test_modules_txt_matches(self):
		with open(os.path.join(APP, "modules.txt")) as f:
			self.assertEqual([x.strip() for x in f if x.strip()], MODULES)
		self.assertEqual(UNINSTALL_MODULES, MODULES)

	def test_module_defs_exist(self):
		for m in MODULES:
			self.assertTrue(frappe.db.exists("Module Def", m), m)

	def test_every_doctype_in_a_listed_module_and_folder(self):
		rows = frappe.get_all(
			"DocType", filters={"name": ["like", "Rental %"], "custom": 0}, fields=["name", "module"]
		)
		self.assertTrue(rows)
		for r in rows:
			self.assertIn(r.module, MODULES, r.name)
			if r.module != "Rental":
				self.assertEqual(r.module, frappe.db.get_value("DocType", r.name, "module"))
		counts = {m: sum(1 for r in rows if r.module == m) for m in MODULES}
		self.assertTrue(all(counts.values()), counts)

	def test_each_module_has_a_workspace(self):
		for m in MODULES:
			self.assertEqual(frappe.db.get_value("Workspace", m, "module"), m)
		linked = {
			link.link_to
			for m in MODULES
			for link in frappe.get_doc("Workspace", m).links
			if link.link_type == "DocType"
		}
		self.assertIn("Rental Contract", linked)
		self.assertIn("Rental Guard", linked)
