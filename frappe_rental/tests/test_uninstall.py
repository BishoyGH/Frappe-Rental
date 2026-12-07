"""A005: uninstall removes what the app added outside its DocTypes, and install restores it.

DDL (custom field columns) commits, so the test cleans up by reinstalling.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.install import after_install
from frappe_rental.services import uninstall
from frappe_rental.services.custom_fields import CUSTOM_FIELDS
from frappe_rental.services.setup import ROLES


class TestUninstall(FrappeTestCase):
	def tearDown(self):
		after_install()
		frappe.reload_doc("rental", "workspace", "rental", force=True)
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
		self.assertFalse(frappe.db.exists("Workspace", uninstall.WORKSPACE))

		# Second run is a no-op.
		again = uninstall.remove_all()
		self.assertEqual(sum(again.values()), 0)
