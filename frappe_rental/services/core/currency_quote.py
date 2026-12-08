"""Multi-currency quoting with a locked exchange rate (F034).

A booking is always priced and invoiced in its own currency. ``quote_currency`` adds a second figure for the
guest: ``quoted_total`` is the grand total converted at ``exchange_rate``. The rate is looked up once (ERPNext's
Currency Exchange records) and then stays on the booking, so later rate moves do not change what the guest was
quoted. Staff can type a rate by hand. Changing the quote currency drops the old rate and looks up a new one.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate


def lookup_rate(from_currency: str, to_currency: str, on_date=None) -> float:
	from erpnext.setup.utils import get_exchange_rate

	return flt(get_exchange_rate(from_currency, to_currency, getdate(on_date) if on_date else None))


def sync(doc, precision: int = 2) -> None:
	"""Lock the rate and fill ``quoted_total``. Safe to run again."""
	if not doc.get("quote_currency") or doc.quote_currency == doc.currency:
		doc.quote_currency = None if doc.get("quote_currency") == doc.currency else doc.get("quote_currency")
		doc.exchange_rate = 0
		doc.quoted_total = 0
		return
	before = None if doc.is_new() else doc.get_doc_before_save()
	if (
		before
		and before.get("quote_currency") != doc.quote_currency
		and flt(doc.exchange_rate) == flt(before.get("exchange_rate"))
	):
		doc.exchange_rate = 0  # the currency changed: the old rate no longer applies
	if flt(doc.exchange_rate) <= 0:
		doc.exchange_rate = lookup_rate(doc.currency, doc.quote_currency, doc.from_datetime)
	if flt(doc.exchange_rate) <= 0:
		frappe.throw(
			_("No exchange rate from {0} to {1}. Enter one on the booking.").format(
				doc.currency, doc.quote_currency
			)
		)
	doc.quoted_total = flt(flt(doc.grand_total) * flt(doc.exchange_rate), precision)
