"""Inbound email to the booking thread (F120)."""

from unittest import mock

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import booking_messages
from frappe_rental.services.operations import inbound_email
from frappe_rental.tests import test_erpnext_sync as t16


class TestInboundEmail(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		cls.email = "guest.reply@example.com"
		frappe.db.set_value("Customer", cls.customer, "email_id", cls.email)

	def comm(self, subject, sender=None, content="Thanks, see you then."):
		doc = frappe.get_doc(
			{
				"doctype": "Communication",
				"communication_type": "Communication",
				"communication_medium": "Email",
				"sent_or_received": "Received",
				"subject": subject,
				"sender": sender or self.email,
				"content": content,
			}
		)
		doc.flags.ignore_permissions = True
		doc.insert()
		return doc

	def messages(self, booking):
		return frappe.get_all(
			"Rental Booking Message",
			{"rental_booking": booking},
			["body", "sender_type", "via_email", "communication"],
		)

	def test_reply_joins_thread_once(self):
		b = self.booking(taxes=False)
		comm = self.comm(f"Re: [{b.name}] A message about your booking")
		rows = self.messages(b.name)
		self.assertEqual(len(rows), 1)
		self.assertEqual(
			(rows[0].sender_type, rows[0].via_email, rows[0].body), ("Customer", 1, "Thanks, see you then.")
		)
		self.assertIsNone(inbound_email.add_from_communication(comm))  # second run adds nothing
		self.assertEqual(len(self.messages(b.name)), 1)
		self.assertTrue(frappe.db.exists("Rental Event Log", {"event": "booking_message_received"}))

	def test_stranger_or_unknown_booking_is_ignored(self):
		b = self.booking(taxes=False)
		self.comm(f"Re: [{b.name}] hi", sender="Mallory <mallory@example.com>")
		self.comm("Re: [RB-1999-00001] hi")
		self.comm("Hello without a number")
		self.assertEqual(self.messages(b.name), [])

	def test_sender_with_display_name_matches(self):
		b = self.booking(taxes=False)
		self.comm(f"[{b.name}]", sender=f"Guest <{self.email.upper()}>")
		self.assertEqual(len(self.messages(b.name)), 1)

	def test_quoted_history_is_cut(self):
		text = inbound_email.reply_text(
			"<div>Yes please.<br>Second line</div><div>On Mon, 5 Jan 2026 at 10:00, Rentals wrote:<br>"
			"&gt; old text</div>"
		)
		self.assertEqual(text, "Yes please.\nSecond line")
		self.assertEqual(inbound_email.reply_text("Hi\n> quoted\nmore"), "Hi")
		self.assertEqual(len(inbound_email.reply_text("x" * 5000)), booking_messages.MAX_LENGTH)

	def test_staff_message_is_emailed_with_the_booking_tag(self):
		b = self.booking(taxes=False)
		with mock.patch("frappe.sendmail") as send:
			out = booking_messages.staff_send(b.name, "Your key is at the desk")
		self.assertTrue(out["emailed"])
		self.assertIn(f"[{b.name}]", send.call_args.kwargs["subject"])
		self.assertEqual(inbound_email.booking_in(send.call_args.kwargs["subject"]), b.name)

	def test_outgoing_mail_is_not_added(self):
		b = self.booking(taxes=False)
		doc = frappe.get_doc(
			{
				"doctype": "Communication",
				"communication_type": "Communication",
				"communication_medium": "Email",
				"sent_or_received": "Sent",
				"subject": f"[{b.name}] x",
				"sender": self.email,
				"content": "out",
			}
		)
		doc.flags.ignore_permissions = True
		doc.insert()
		self.assertEqual(self.messages(b.name), [])
