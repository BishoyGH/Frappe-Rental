import base64

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import attachments as api
from frappe_rental.services.setup import attachments

PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode()


class TestAttachments(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_validation(self):
		with self.assertRaises(frappe.ValidationError):
			api.add_file("User", "Administrator", "a.png", PNG)
		doc = frappe._dict(doctype="Rental Booking", name="RB-NOPE")
		with self.assertRaises(frappe.ValidationError):
			attachments.add(doc, "a.exe", "data:application/x-msdownload;base64,AAAA")
		with self.assertRaises(frappe.ValidationError):
			attachments.add(doc, "a.png", "data:image/png;base64," + "A" * (8 * 1024 * 1024))
		self.assertEqual(attachments._safe_name("../../etc/passwd.sh", "png"), "etc_passwd.png")
