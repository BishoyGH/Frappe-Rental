"""Card payment surcharge (F068): a percent set in Rental Settings, added on top of what is owed.

``breakdown`` only calculates. Charging it at the gateway is a follow-up, so the customer is never charged an
amount that does not match an invoice until that wiring is built and tested.
"""

import frappe
from frappe import _
from frappe.utils import flt

CARD_METHODS = {"card", "stripe", "tap"}


def percent() -> float:
	return flt(frappe.db.get_single_value("Rental Settings", "card_surcharge_percent"))


def breakdown(amount, method: str = "card", precision: int = 2, rate=None) -> dict:
	amount = flt(amount, precision)
	if amount < 0:
		frappe.throw(_("The amount cannot be negative"))
	rate = percent() if rate is None else flt(rate)
	if rate < 0 or rate > 100:
		frappe.throw(_("The surcharge must be between 0 and 100 percent"))
	applies = str(method or "").lower() in CARD_METHODS and rate > 0
	fee = flt(amount * rate / 100, precision) if applies else 0.0
	return {
		"amount": amount,
		"surcharge": fee,
		"total": flt(amount + fee, precision),
		"percent": rate if applies else 0.0,
	}
