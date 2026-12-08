"""Quotes (F019): a priced offer that holds the availability for N days and converts to a booking.

Sending a quote creates a held booking (so the units are reserved and the price comes from the normal pricing
engine) and keeps the hold until the end of the quote's last valid day. Accepting confirms that booking;
declining or letting it lapse releases the hold. The quote total is the booking total, so the two cannot differ.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, get_datetime, getdate, now_datetime, today

from frappe_rental.services.core import customer_language
from frappe_rental.services.setup import rtl

DOCTYPE = "Rental Quote"
MAX_DAYS = 90


def validate_quote(doc) -> None:
	if get_datetime(doc.to_datetime) <= get_datetime(doc.from_datetime):
		frappe.throw(_("The end must be after the start"))
	if flt(doc.qty) <= 0:
		doc.qty = 1
	doc.valid_days = cint(doc.valid_days) or 7
	if not 1 <= doc.valid_days <= MAX_DAYS:
		frappe.throw(_("A quote is valid for 1 to {0} days").format(MAX_DAYS))


def _end_of_day(day):
	return get_datetime(f"{getdate(day)} 23:59:59")


def _locked(name: str):
	frappe.db.get_value(DOCTYPE, name, "status", for_update=True)
	return frappe.get_doc(DOCTYPE, name)


def send(name: str) -> dict:
	"""Price the quote and hold the availability until it lapses."""
	from frappe_rental.services.core import lifecycle

	quote = _locked(name)
	if quote.status != "Draft":
		frappe.throw(_("Only a draft quote can be sent"))
	item = frappe.db.get_value("Rental Item", quote.rental_item, ["rental_type", "location"], as_dict=True)
	valid_until = add_days(today(), quote.valid_days)
	booking = frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"customer": quote.customer,
			"rental_type": item.rental_type,
			"location": item.location,
			"from_datetime": quote.from_datetime,
			"to_datetime": quote.to_datetime,
			"lines": [{"rental_item": quote.rental_item, "qty": quote.qty}],
		}
	).insert()
	lifecycle.place_hold(booking)
	booking.db_set("hold_expires_on", _end_of_day(valid_until))
	quote.db_set(
		{
			"status": "Sent",
			"booking": booking.name,
			"total": flt(booking.grand_total),
			"valid_until": valid_until,
			"access_token": quote.access_token or frappe.generate_hash(length=32),
		}
	)
	quote.reload()
	_email(quote, flt(booking.grand_total), valid_until)
	return {
		"quote": name,
		"booking": booking.name,
		"total": flt(booking.grand_total),
		"valid_until": valid_until,
		"link": link(quote),
	}


def _email(quote, total: float, valid_until) -> None:
	"""Tell the customer about the quote when they have an email address (queued, never blocks the send)."""
	email = frappe.db.get_value("Customer", quote.customer, "email_id")
	if not email:
		return
	item = frappe.db.get_value("Rental Item", quote.rental_item, "item_name") or quote.rental_item
	try:
		with customer_language.using(quote.customer) as lang:
			rtl.mail(
				[email],
				_("Your quote {0}").format(quote.name),
				_("{0}: {1} to {2}. Total {3}. We hold it for you until {4}.").format(
					item, quote.from_datetime, quote.to_datetime, total, valid_until
				)
				+ f"<p><a href='{link(quote)}'>{_('Review and accept this quote')}</a></p>",
				lang,
				now=False,
			)
	except frappe.OutgoingEmailError:  # no outgoing account yet: the quote itself is still valid
		frappe.log_error(title="Rental quote email not sent")


def link(quote) -> str:
	"""The customer's accept link (the token is the only credential, so it is long and random)."""
	return frappe.utils.get_url(f"/rental/quote/{quote.access_token}")


def _by_token(token: str):
	name = frappe.db.get_value(DOCTYPE, {"access_token": token}) if token and len(token) >= 32 else None
	if not name:
		frappe.throw(_("This quote link is not valid"), frappe.DoesNotExistError)
	return frappe.get_doc(DOCTYPE, name)


def view_by_token(token: str) -> dict:
	"""What the customer sees at their link: the offer, never the staff note or the token."""
	quote = _by_token(token)
	if quote.status == "Sent" and getdate(quote.valid_until) < getdate(today()):
		status = "Expired"
	else:
		status = quote.status
	item = frappe.db.get_value("Rental Item", quote.rental_item, "item_name") or quote.rental_item
	return {
		"item": item,
		"qty": quote.qty,
		"from_datetime": quote.from_datetime,
		"to_datetime": quote.to_datetime,
		"total": flt(quote.total),
		"currency": frappe.db.get_value("Rental Booking", quote.booking, "currency")
		if quote.booking
		else None,
		"valid_until": quote.valid_until,
		"status": status,
		"can_respond": status == "Sent",
	}


def respond_by_token(token: str, accept_it: bool) -> dict:
	"""The customer accepts or declines from the link. The token stands in for a login, so the booking is
	confirmed with system rights; only this quote's own booking is ever touched."""
	quote = _by_token(token)
	if quote.status != "Sent":
		return view_by_token(token)  # already answered: show the outcome, change nothing
	if accept_it:
		from frappe_rental.services.core import checkout

		with checkout._as_system():  # ERPNext side effects of confirming; scoped to this quote's booking
			accept(quote.name)
	else:
		decline(quote.name)
	return view_by_token(token)


def accept(name: str) -> dict:
	"""Confirm the held booking. Fails (and changes nothing) when the booking cannot be confirmed yet."""
	quote = _locked(name)
	if quote.status != "Sent":
		frappe.throw(_("Only a sent quote can be accepted"))
	if getdate(quote.valid_until) < getdate(today()):
		_lapse(quote)
		frappe.throw(_("This quote has expired"))
	booking = frappe.get_doc("Rental Booking", quote.booking)
	booking.submit()
	quote.db_set("status", "Converted")
	return {"quote": name, "booking": booking.name, "status": booking.status}


def decline(name: str) -> None:
	quote = _locked(name)
	if quote.status != "Sent":
		frappe.throw(_("Only a sent quote can be declined"))
	_release(quote)
	quote.db_set("status", "Declined")


def _release(quote) -> None:
	from frappe_rental.services.core import lifecycle

	booking = frappe.get_doc("Rental Booking", quote.booking)
	if booking.docstatus == 0 and booking.status == "Hold":
		lifecycle.cancel(booking)


def _lapse(quote) -> None:
	_release(quote)
	quote.db_set("status", "Expired")


def expire(now=None) -> int:
	"""Daily: sent quotes past their last day expire and release their hold."""
	cutoff = getdate(now or now_datetime())
	names = frappe.get_all(DOCTYPE, filters={"status": "Sent", "valid_until": ["<", cutoff]}, pluck="name")
	for name in names:
		_lapse(frappe.get_doc(DOCTYPE, name))
	return len(names)
