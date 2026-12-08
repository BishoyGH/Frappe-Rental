"""A005: uninstall removes what the app added outside its DocTypes, and install restores it.

DDL (custom field columns) commits, so the test cleans up by reinstalling.
"""

from unittest import mock

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.install import after_install
from frappe_rental.services.setup import uninstall
from frappe_rental.services.setup.custom_fields import CUSTOM_FIELDS
from frappe_rental.services.setup.setup import ROLES


class TestUninstall(FrappeTestCase):
	def setUp(self):
		# Frappe v16 validates Vue-component fields against the built assets, which a test bench may lack.
		# v15 has no such module, so nothing is patched there.
		try:
			import frappe.utils.island  # noqa: F401
		except ImportError:
			return
		patcher = mock.patch("frappe.utils.island.get_ui_islands", return_value=[])
		patcher.start()
		self.addCleanup(patcher.stop)

	def tearDown(self):
		after_install()
		for module in uninstall.MODULES:
			scrubbed = frappe.scrub(module)
			frappe.reload_doc(scrubbed, "workspace", scrubbed, force=True)
		frappe.db.commit()

	def test_remove_all_then_reinstall(self):
		after_install()
		self.assertTrue(frappe.db.exists("Role", ROLES[0]))
		self.assertTrue(frappe.db.exists("Print Format", "Rental Booking Confirmation"))

		uninstall.before_uninstall()
		for doctype, fields in CUSTOM_FIELDS.items():
			for f in fields:
				self.assertFalse(
					frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": f["fieldname"]})
				)
		for role in ROLES:
			self.assertFalse(frappe.db.exists("Role", role))
		self.assertFalse(frappe.db.exists("Print Format", "Rental Booking Confirmation"))
		self.assertFalse(frappe.db.exists("Notification", "Rental: booking confirmed"))
		for workspace in uninstall.MODULES:
			self.assertFalse(frappe.db.exists("Workspace", workspace))

		# Second run is a no-op.
		again = uninstall.remove_all()
		self.assertEqual(sum(again.values()), 0)
