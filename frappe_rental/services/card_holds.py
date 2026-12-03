"""Card pre-authorisation holds for deposits (F055).

A hold reserves money on the customer's card without taking it. At check-in the staff either capture it (all or
part), which books the amount into the booking's deposit exactly like a cash deposit, or release it when
nothing is owed. Holds are idempotent: capturing or releasing a finished hold changes nothing.

Providers are adapters with ``authorize``, ``capture`` and ``release``; Stripe ships here (manual-capture
PaymentIntents) and others register in ``HOLD_PROVIDERS``. Card details never touch this server: the browser
gets a ``payment_method`` token from the provider and only that token is passed in.
"""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from frappe_rental.services import deposits, payments

DOCTYPE = "Rental Card Hold"


class StripeHoldAdapter(payments.StripeAdapter):
	def authorize(self, hold, payment_method: str) -> str:
		body = self._post(
			"/payment_intents",
			{
				"amount": int(round(flt(hold.amount, 2) * 100)),
				"currency": (hold.currency or "").lower(),
				"payment_method": payment_method,
				"capture_method": "manual",
				"confirm": "true",
				"metadata[rental_booking]": hold.rental_booking,
			},
		)
		if body.get("status") != "requires_capture":
			frappe.throw(_("The card could not be authorised"))
		return body["id"]

	def capture(self, hold, amount: float) -> None:
		self._post(
			f"/payment_intents/{hold.reference}/capture", {"amount_to_capture": int(round(amount * 100))}
		)

	def release(self, hold) -> None:
		self._post(f"/payment_intents/{hold.reference}/cancel", {})


HOLD_PROVIDERS = {"Stripe": StripeHoldAdapter}


def adapter():
	name = frappe.db.get_single_value("Rental Settings", "payment_provider")
	cls = HOLD_PROVIDERS.get(name or "")
	if not cls:
		frappe.throw(_("Card holds are not available with the configured payment provider"))
	return cls()


def authorize(booking, payment_method: str, amount=None) -> str:
	"""Place a hold of ``amount`` (default: the deposit still due). Returns the hold name."""
	if not payment_method:
		frappe.throw(_("A card is required"))
	if amount is None:
		amount = flt(booking.deposit_required) - flt(booking.deposit_paid)
	amount = flt(amount, 2)
	if amount <= 0:
		frappe.throw(_("Nothing is due for this booking"))
	provider = adapter()
	hold = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_booking": booking.name,
			"amount": amount,
			"currency": booking.currency,
			"provider": provider.name,
		}
	)
	hold.insert(ignore_permissions=True)  # the API checked the caller may edit the booking
	try:
		reference = provider.authorize(hold, payment_method)
	except Exception:
		frappe.delete_doc(DOCTYPE, hold.name, force=True, ignore_permissions=True)  # nothing was reserved
		raise
	hold.db_set({"reference": reference, "authorized_on": now_datetime()})
	return hold.name


def capture(name: str, amount=None) -> str | None:
	"""Take all (default) or part of an authorised hold into the booking's deposit. Returns the deposit entry."""
	hold = _lock(name)
	if hold.status == "Captured":
		return hold.voucher
	if hold.status != "Authorized":
		frappe.throw(_("Hold {0} is {1}").format(hold.name, _(hold.status)))
	amount = flt(hold.amount if amount is None else amount, 2)
	if amount <= 0 or amount > flt(hold.amount, 2):
		frappe.throw(_("Capture between 0 and the held amount"))
	adapter().capture(hold, amount)
	booking = frappe.get_doc("Rental Booking", hold.rental_booking)
	deposit = frappe.db.get_value("Rental Deposit", {"rental_booking": booking.name}) or deposits.request(
		booking
	)
	account = frappe.db.get_single_value("Rental Settings", "payment_account")
	voucher = deposits.collect(deposit, amount, cash_account=account, reference=hold.reference)
	hold.db_set({"status": "Captured", "captured_amount": amount, "deposit": deposit, "voucher": voucher})
	return voucher


def release(name: str) -> str:
	"""Give the reserved money back. Returns the hold's status."""
	hold = _lock(name)
	if hold.status == "Authorized":
		adapter().release(hold)
		hold.db_set("status", "Released")
		return "Released"
	if hold.status == "Released":
		return "Released"
	frappe.throw(_("Hold {0} is {1}").format(hold.name, _(hold.status)))


def _lock(name: str):
	frappe.db.sql(f"select name from `tab{DOCTYPE}` where name = %s for update", name)
	return frappe.get_doc(DOCTYPE, name)
