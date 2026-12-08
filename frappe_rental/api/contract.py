"""Contract signing API (T41) for the portal and staff app. Checks, then calls services.esign."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from frappe_rental.permissions import require_signed_in, require_staff
from frappe_rental.services.billing import invoicing
from frappe_rental.services.contracts import contract_insights, esign
from frappe_rental.services.setup.idempotency import idempotent


def _contract(name: str, staff: bool = False):
	if not name or not frappe.db.exists("Rental Contract", name):
		frappe.throw(_("Contract not found"), frappe.DoesNotExistError)
	doc = frappe.get_doc("Rental Contract", name)
	allowed = (
		frappe.has_permission("Rental Contract", "write", doc) if staff else esign.can_sign_for(doc.customer)
	)
	if not allowed:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return doc


@frappe.whitelist(methods=["GET", "POST"])
def terms(name: str) -> dict:
	doc = _contract(name)
	return {
		"name": doc.name,
		"status": doc.status,
		"html": doc.rendered_terms,
		"require_otp": doc.require_otp,
		"signed_on": doc.signed_on,
	}


@frappe.whitelist(methods=["POST"])
def request_signature(name: str) -> dict:
	doc = _contract(name, staff=True)
	esign.request_signature(doc)
	return {"status": doc.status}


@frappe.whitelist(methods=["POST"])
def request_otp(name: str) -> dict:
	esign.request_otp(_contract(name))
	return {"sent": True}


@frappe.whitelist(methods=["POST"])
def sign(
	name: str, signer_name: str, signature: str, signature_type: str = "Typed", otp: str | None = None
) -> dict:
	doc = _contract(name)
	esign.customer_sign(doc, signer_name, signature, signature_type, otp)
	return {"signed_on": doc.signed_on}


@frappe.whitelist(methods=["POST"])
def countersign(name: str) -> dict:
	doc = _contract(name, staff=True)
	esign.countersign(doc)
	return {"status": doc.status, "signed_pdf": doc.signed_pdf}


@frappe.whitelist(methods=["POST"])
def invoice_due(name: str) -> dict:
	"""Bill the contract's pending charges up to today (the Desk button; same service as the scheduled run)."""
	doc = _contract(name, staff=True)
	if not frappe.has_permission("Sales Invoice", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {"invoices": invoicing.invoice_contract_events_all(doc.name)}


# Maintenance visits (T46)


@frappe.whitelist(methods=["POST"])
@idempotent
def request_service(name: str, notes: str, idempotency_key: str | None = None) -> dict:
	"""Customer (portal) or staff asks for an unplanned visit."""
	doc = _contract(name)
	if not frappe.has_permission("Rental Contract", "write", doc):
		doc.flags.ignore_permissions = (
			True  # a customer who may sign for it (checked by _contract) asks for a visit
		)
	from frappe_rental.services.operations import visits

	return {"visit": visits.request_service(doc, notes)}


@frappe.whitelist(methods=["POST"])
def assign_visit(name: str, visit: str, technician: str, start: str, hours: float = 2) -> dict:
	doc = _contract(name, staff=True)
	from frappe_rental.services.operations import visits

	return {"booking": visits.assign(doc, visit, technician, start, float(hours or 2))}


@frappe.whitelist(methods=["POST"])
def complete_visit(name: str, visit: str, notes: str | None = None) -> dict:
	doc = _contract(name, staff=True)
	from frappe_rental.services.operations import visits

	visits.complete(doc, visit, notes)
	return {"status": "Done"}


# Screens (T47)


@frappe.whitelist(methods=["GET", "POST"])
def listing(
	status: str | None = None, search: str | None = None, start: int = 0, page_length: int = 20
) -> dict:
	require_staff()
	from frappe_rental.services.contracts import contract_views

	return contract_views.listing(status or None, search or None, start, page_length)


@frappe.whitelist(methods=["GET", "POST"])
def detail(name: str) -> dict:
	require_staff()
	from frappe_rental.services.contracts import contract_views

	return contract_views.detail(name)


@frappe.whitelist(methods=["GET", "POST"])
def renewal_preview(
	name: str,
	term_months: int | None = None,
	indexation_percent: float | None = None,
	prices: str | dict | None = None,
) -> dict:
	"""Staff: the current and proposed next term side by side. Changes nothing. ``prices`` tries new prices."""
	from frappe_rental.services.contracts import renewal

	return renewal.preview(
		_contract(name, staff=True), term_months, indexation_percent, frappe.parse_json(prices)
	)


@frappe.whitelist(methods=["POST"])
def renew_now(
	name: str,
	term_months: int | None = None,
	indexation_percent: float | None = None,
	prices: str | dict | None = None,
) -> dict:
	"""Staff: accept the proposal and create the next term (idempotent). ``prices`` sets new per-machine prices."""
	from frappe_rental.services.contracts import renewal

	return {
		"renewal": renewal.renew(
			_contract(name, staff=True), term_months, indexation_percent, frappe.parse_json(prices)
		)
	}


def _signed_in() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in to see your contracts"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def my_contracts() -> dict:
	require_signed_in()
	from frappe_rental.services.contracts import contract_views

	_signed_in()
	return contract_views.my_listing()


@frappe.whitelist(methods=["GET", "POST"])
def my_contract(name: str) -> dict:
	require_signed_in()
	from frappe_rental.services.contracts import contract_views

	_signed_in()
	return contract_views.my_detail(name)


@frappe.whitelist(methods=["POST"])
def my_request_renewal(name: str, term_months: int | None = None, note: str | None = None) -> dict:
	"""A customer asks to renew one of their running contracts (F331). Staff approve in the review queue."""
	require_signed_in()
	from frappe_rental.services.contracts import contract_views, renewal_requests

	_signed_in()
	return renewal_requests.request(contract_views.customer_contract(name), term_months, note)


@frappe.whitelist(methods=["GET", "POST"])
def summary(name: str) -> dict:
	"""Plain-language summary for the signed-in customer or staff (F249)."""
	doc = _contract(name)
	return {"name": doc.name, "summary": contract_insights.summary(doc.name)}


@frappe.whitelist(methods=["GET", "POST"])
def renewal_pipeline(months: int = 12) -> dict:
	"""Staff: contracts ending soon, by month (F240)."""
	if not frappe.has_permission("Rental Contract", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return contract_insights.renewal_pipeline(months=int(months))


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])  # the SPA helper posts
@rate_limit(limit=30, seconds=60)
def verify_signed(contract: str, code: str, fingerprint: str | None = None) -> dict:
	"""Guest: check a signed contract PDF by the address and code printed on it (F176)."""
	from frappe_rental.services.contracts import contract_verify

	return contract_verify.verify(contract, code, fingerprint)
