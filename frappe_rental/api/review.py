"""Review endpoints (F072): customers review their own returned booking; staff moderate."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_signed_in, require_staff
from frappe_rental.services.core import reviews


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=300)
def submit_review(booking: str, rating: int, comment: str | None = None, title: str | None = None) -> dict:
	require_signed_in()
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to leave a review"), frappe.PermissionError)
	return {"review": reviews.submit(booking, int(rating), comment, title)}


@frappe.whitelist(methods=["POST"])
def moderate_review(review: str, approve: int, reply: str | None = None) -> dict:
	require_staff()
	return reviews.moderate(review, bool(int(approve)), reply)


@frappe.whitelist(methods=["GET", "POST"])
def pending(limit: int = 50) -> list[dict]:
	"""Staff: reviews waiting for a decision."""
	if not frappe.has_permission(reviews.DOCTYPE, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_list(
		reviews.DOCTYPE,
		filters={"status": "Pending"},
		fields=["name", "booking", "customer", "rental_item", "rating", "title", "comment", "creation"],
		order_by="creation asc",
		limit_page_length=min(max(int(limit), 1), 200),
	)
