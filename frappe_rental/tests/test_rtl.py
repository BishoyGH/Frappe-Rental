"""Right-to-left PDFs and emails (F198)."""

from unittest import mock

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.contracts import esign
from frappe_rental.services.setup import rtl
from frappe_rental.tests.test_contracts import make_contract
from frappe_rental.tests.utils import make_customer


class TestRtl(FrappeTestCase):
	def test_wrap_only_for_rtl_languages(self):
		self.assertEqual(rtl.wrap("<p>x</p>", "en"), "<p>x</p>")
		self.assertEqual(rtl.wrap("<p>x</p>", "de"), "<p>x</p>")
		for lang in ("ar", "ar-EG", "he", "fa", "ur"):
			out = rtl.wrap("<p>x</p>", lang)
			self.assertIn('dir="rtl"', out)
			self.assertIn("text-align:right", out)
		self.assertTrue(rtl.is_rtl("ar_EG"))

	def test_uses_current_language_by_default(self):
		before = frappe.local.lang
		try:
			frappe.local.lang = "ar"
			self.assertIn('dir="rtl"', rtl.wrap("x"))
			frappe.local.lang = "en"
			self.assertNotIn("dir=", rtl.wrap("x"))
		finally:
			frappe.local.lang = before

	def test_mail_and_pdf_are_wrapped(self):
		with mock.patch("frappe.sendmail") as send:
			rtl.mail(["a@example.com"], "s", "<p>m</p>", "ar", now=False)
		self.assertIn('dir="rtl"', send.call_args.kwargs["message"])
		with mock.patch("frappe.utils.pdf.get_pdf", return_value=b"x") as get:
			rtl.pdf("<p>m</p>", "ar")
		self.assertIn('dir="rtl"', get.call_args.args[0])

	def test_signing_code_email_and_signed_pdf_follow_the_customer_language(self):
		doc = make_contract()
		frappe.db.set_value("Language", "ar", "enabled", 1)
		frappe.db.set_value("Customer", doc.customer, {"language": "ar", "email_id": "rtl@example.com"})
		esign.request_signature(doc)
		with mock.patch("frappe.sendmail") as send:
			esign.request_otp(doc)
		self.assertIn('dir="rtl"', send.call_args.kwargs["message"])
		with mock.patch("frappe.utils.pdf.get_pdf", return_value=b"x") as get:
			esign.customer_sign(doc, "Jane", "Jane")
			try:
				esign._signed_pdf(frappe.get_doc("Rental Contract", doc.name))
			except Exception:
				pass  # the fake bytes are not a PDF; only the html matters here
		self.assertIn('dir="rtl"', get.call_args.args[0])

	def test_english_customer_gets_plain_output(self):
		customer = make_customer()
		frappe.db.set_value("Customer", customer, "language", "en")
		with mock.patch("frappe.sendmail") as send:
			rtl.mail(["a@example.com"], "s", "<p>m</p>", "en")
		self.assertNotIn("dir=", send.call_args.kwargs["message"])
