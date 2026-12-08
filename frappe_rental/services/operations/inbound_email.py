"""Inbound email to the booking thread (F120).

Staff messages to a customer are emailed with the booking number in the subject (``[RB-2026-00012]``). When the
customer replies, the Email Account that receives it stores a Communication; this hook finds the booking number in
the subject and adds the reply to the booking's message thread as a customer message, so staff see it next to the
portal messages and the usual in-app alert fires.

Safeguards: the sender must be an address of the booking's customer (their email or a linked Contact's), so a
stranger quoting a booking number cannot write into the thread; quoted history and signatures are cut off; each
Communication is added once; the text is plain and at most 1000 characters. Mail that does not match is left alone.
"""

import re

import frappe
from frappe import _
from frappe.utils import cstr, strip_html

from frappe_rental.services.core import booking_messages, customer_language
from frappe_rental.services.operations import events
from frappe_rental.services.setup import rtl

BOOKING_RE = re.compile(r"\bRB-\d{4}-\d{3,}\b", re.IGNORECASE)
QUOTE_STARTS = (
	re.compile(r"^\s*>"),
	re.compile(r"^\s*On .{5,120} wrote:\s*$", re.IGNORECASE),
	re.compile(r"^\s*-{2,}\s*(Original Message|Forwarded message)", re.IGNORECASE),
	re.compile(r"^\s*From:\s.+", re.IGNORECASE),
	re.compile(r"^\s*(--|__)\s*$"),
)


def booking_in(subject: str | None) -> str | None:
	"""The booking named in a subject line, when it exists."""
	for match in BOOKING_RE.findall(subject or ""):
		name = match.upper()
		if frappe.db.exists("Rental Booking", name):
			return name
	return None


def tag(booking: str) -> str:
	return f"[{booking}]"


def customer_addresses(customer: str) -> set[str]:
	out = set()
	main = frappe.db.get_value("Customer", customer, "email_id")
	if main:
		out.add(main.strip().lower())
	for contact in frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Contact", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	):
		for row in frappe.get_all("Contact Email", {"parent": contact}, pluck="email_id"):
			out.add(row.strip().lower())
	return out


def reply_text(content: str | None) -> str:
	"""The new part of an email reply: tags removed, quoted history and signature cut off."""
	text = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", cstr(content))
	text = strip_html(text).replace("\r", "")
	lines = []
	for line in text.split("\n"):
		if any(p.match(line) for p in QUOTE_STARTS) and lines:
			break
		lines.append(line)
	return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()[: booking_messages.MAX_LENGTH]


def _sender(comm) -> str:
	match = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", cstr(comm.sender))
	return match.group(0).lower() if match else ""


def add_from_communication(comm) -> str | None:
	"""Add one received email to its booking's thread. Returns the message name, or None when it does not apply."""
	name = booking_in(comm.subject)
	if not name:
		return None
	if frappe.db.exists("Rental Booking Message", {"communication": comm.name}):
		return None
	booking = frappe.db.get_value("Rental Booking", name, ["customer", "docstatus"], as_dict=True)
	if not booking or _sender(comm) not in customer_addresses(booking.customer):
		return None
	body = reply_text(comm.content)
	if not body:
		return None
	if (
		frappe.db.count("Rental Booking Message", {"rental_booking": name})
		>= booking_messages.MAX_PER_BOOKING
	):
		return None
	doc = frappe.get_doc(
		{
			"doctype": booking_messages.DOCTYPE,
			"rental_booking": name,
			"customer": booking.customer,
			"sender_type": "Customer",
			"body": body,
			"communication": comm.name,
			"via_email": 1,
		}
	)
	doc.flags.ignore_permissions = True  # the sender address was matched to the booking's customer above
	doc.insert()
	events.emit("booking_message_received", doc)
	return doc.name


def on_communication(doc, method=None) -> None:
	"""Communication after_insert hook. Never lets a bad email break the mail pull."""
	if doc.get("sent_or_received") != "Received" or doc.get("communication_type") != "Communication":
		return
	try:
		add_from_communication(doc)
	except Exception:
		frappe.log_error(title=_("Inbound booking email failed"))


def notify_customer(booking_name: str, body: str) -> bool:
	"""Email a staff message to the customer, with the booking number in the subject so the reply finds its way back."""
	customer = frappe.db.get_value("Rental Booking", booking_name, "customer")
	email = frappe.db.get_value("Customer", customer, "email_id") if customer else None
	if not email:
		return False
	try:
		with customer_language.using(customer) as lang:
			rtl.mail(
				[email],
				f"{tag(booking_name)} " + _("A message about your booking"),
				"<p>"
				+ frappe.utils.escape_html(body).replace("\n", "<br>")
				+ "</p><p>"
				+ _("Reply to this email to answer us.")
				+ "</p>",
				lang,
				now=False,
			)
		return True
	except frappe.OutgoingEmailError:  # no outgoing account yet: the message is still in the thread
		return False
