"""Quote endpoints (F019). Staff only: quotes are created and sent from the staff app."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.services.core import quotes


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


@frappe.whitelist(methods=["GET", "POST"])
def listing(status: str | None = None, limit: int = 100) -> list[dict]:
	"""Staff: quotes, newest first, optionally one status."""
	_need("read")
	filters = {"status": status} if status else {}
	return frappe.get_list(
		quotes.DOCTYPE,
		filters=filters,
		fields=[
			"name",
			"customer",
			"rental_item",
			"status",
			"from_datetime",
			"to_datetime",
			"total",
			"valid_until",
			"booking",
		],
		order_by="creation desc",
		limit_page_length=min(max(int(limit), 1), 200),
	)


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])  # the SPA helper posts
@rate_limit(limit=30, seconds=60)
def view_by_token(token: str) -> dict:
	"""Guest: the quote behind the link in the customer's email."""
	return quotes.view_by_token(token)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60)
def respond_by_token(token: str, accept: int = 1) -> dict:
	"""Guest: accept (1) or decline (0) the quote from the link."""
	return quotes.respond_by_token(token, bool(int(accept)))
