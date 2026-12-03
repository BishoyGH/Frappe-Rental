"""Quote endpoints (F019). Staff only: quotes are created and sent from the staff app."""

import frappe
from frappe import _

from frappe_rental.services import quotes


def _need(ptype: str) -> None:
	if not frappe.has_permission(quotes.DOCTYPE, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
def create_quote(
	customer: str,
	rental_item: str,
	from_datetime: str,
	to_datetime: str,
	qty: float = 1,
	valid_days: int = 7,
	note: str | None = None,
) -> dict:
	_need("create")
	doc = frappe.get_doc(
		{
			"doctype": quotes.DOCTYPE,
			"customer": customer,
			"rental_item": rental_item,
			"from_datetime": from_datetime,
			"to_datetime": to_datetime,
			"qty": float(qty or 1),
			"valid_days": int(valid_days or 7),
			"note": note,
		}
	).insert()
	return {"quote": doc.name}


@frappe.whitelist(methods=["POST"])
def send_quote(quote: str) -> dict:
	_need("write")
	return quotes.send(quote)


@frappe.whitelist(methods=["POST"])
def accept_quote(quote: str) -> dict:
	_need("write")
	return quotes.accept(quote)


@frappe.whitelist(methods=["POST"])
def decline_quote(quote: str) -> dict:
	_need("write")
	quotes.decline(quote)
	return {"status": "Declined"}
