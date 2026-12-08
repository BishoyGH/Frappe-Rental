"""Gift card endpoints (F028)."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.services.core import gift_cards


@frappe.whitelist(methods=["POST"])
def issue_card(
	amount: float,
	purchaser: str | None = None,
	recipient_email: str | None = None,
	expires_on: str | None = None,
	message: str | None = None,
) -> dict:
	"""Staff: issue a gift card and get its code."""
	if not frappe.has_permission(gift_cards.DOCTYPE, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"code": gift_cards.issue(float(amount), purchaser, recipient_email, expires_on, message)}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=300)
def redeem_card(code: str, customer: str | None = None) -> dict:
	"""A signed-in customer redeems a code into their own credit; staff may redeem for a customer."""
	from frappe_rental.services.core import checkout

	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to redeem a gift card"), frappe.PermissionError)
	mine = checkout.my_customers()
	staff = frappe.has_permission(gift_cards.DOCTYPE, "write")
	if customer and not staff and customer not in mine:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	target = customer or (mine[0] if mine else None)
	if not target:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return gift_cards.redeem(code, target)


@frappe.whitelist(methods=["POST"])
def cancel_card(code: str) -> dict:
	if not frappe.has_permission(gift_cards.DOCTYPE, "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	gift_cards.cancel(code)
	return {"status": "Cancelled"}


@frappe.whitelist(methods=["GET", "POST"])
def listing(status: str | None = None, limit: int = 100) -> list[dict]:
	"""Staff: gift cards, newest first, optionally one status."""
	if not frappe.has_permission(gift_cards.DOCTYPE, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	filters = {"status": status} if status else {}
	return frappe.get_list(
		gift_cards.DOCTYPE,
		filters=filters,
		fields=[
			"name",
			"code",
			"status",
			"amount",
			"expires_on",
			"purchaser",
			"recipient_email",
			"redeemed_by",
		],
		order_by="creation desc",
		limit_page_length=min(max(int(limit), 1), 200),
	)
