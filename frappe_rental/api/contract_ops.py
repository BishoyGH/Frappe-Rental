"""Contract operations API (F232, F233, F234, F236, F237, F238, F051, F248). Checks, then calls services."""

import json

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in, require_staff
from frappe_rental.services.billing import overdue_risk, provider_payouts
from frappe_rental.services.contracts import amendment_requests, clause_versions, contract_bulk
from frappe_rental.services.operations import escalation, sla, visits
from frappe_rental.services.setup.idempotency import idempotent


def _contract(name: str, perm: str = "read"):
	if not name or not frappe.db.exists("Rental Contract", name):
		frappe.throw(_("Contract not found"), frappe.DoesNotExistError)
	doc = frappe.get_doc("Rental Contract", name)
	if not frappe.has_permission("Rental Contract", perm, doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return doc


def _json(value) -> dict:
	if isinstance(value, str):
		try:
			value = json.loads(value or "{}")
		except ValueError:
			frappe.throw(_("Changes must be valid JSON"))
	return value or {}


# Amendment approval (F232)


@frappe.whitelist(methods=["POST"])
@idempotent
def request_amendment(
	contract: str,
	reason: str,
	changes: str | dict,
	effective_date: str | None = None,
	idempotency_key: str | None = None,
) -> dict:
	require_staff()
	return {"name": amendment_requests.request(contract, reason, _json(changes), effective_date)}


@frappe.whitelist(methods=["GET", "POST"])
def amendment_requests_for(contract: str | None = None, pending_only: int = 0) -> list[dict]:
	if not frappe.has_permission("Rental Contract", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if contract and int(pending_only or 0) == 0:
		return amendment_requests.for_contract(contract)
	return amendment_requests.pending(contract)


@frappe.whitelist(methods=["POST"])
def decide_amendment(name: str, approve: int, note: str | None = None) -> dict:
	require_staff()
	return amendment_requests.decide(name, bool(int(approve)), note)


# Clause versions (F237)


@frappe.whitelist(methods=["GET", "POST"])
def clause_library() -> list[dict]:
	"""Clauses with their current version, for the library screen."""
	require_staff()
	return frappe.get_list(
		"Rental Clause",
		fields=["name", "title", "category", "version", "disabled", "modified"],
		order_by="title asc",
		limit_page_length=500,
	)


@frappe.whitelist(methods=["GET", "POST"])
def clause_versions_list(clause: str) -> list[dict]:
	require_staff()
	return clause_versions.versions(clause)


@frappe.whitelist(methods=["GET", "POST"])
def clause_compare(clause: str, old: int, new: int) -> dict:
	require_staff()
	return clause_versions.compare(clause, int(old), int(new))


# Bulk generation (F238)


@frappe.whitelist(methods=["POST"])
def bulk_contracts(
	terms_template: str,
	customers: str | list,
	start_date: str,
	end_date: str | None = None,
	values: str | dict | None = None,
	send: int = 0,
) -> dict:
	require_staff()
	if isinstance(customers, str):
		customers = json.loads(customers or "[]")
	return contract_bulk.generate(
		terms_template, customers, start_date, end_date, _json(values), bool(int(send or 0))
	)


# Rent escalation (F051)


@frappe.whitelist(methods=["GET", "POST"])
def escalation_preview(name: str, percent: float, effective_date: str) -> dict:
	return escalation.preview(_contract(name), float(percent), effective_date)


@frappe.whitelist(methods=["POST"])
def escalate_rent(name: str, percent: float, effective_date: str) -> dict:
	return escalation.apply(_contract(name, "write"), float(percent), effective_date)


# SLA (F233)


@frappe.whitelist(methods=["GET", "POST"])
def sla_report(name: str) -> dict:
	require_staff()
	return sla.report(name)


@frappe.whitelist(methods=["POST"])
def apply_sla_credits(name: str) -> dict:
	_contract(name, "write")
	return sla.apply_credits(name)


# Multi-site schedule (F236)


@frappe.whitelist(methods=["GET", "POST"])
def site_schedule(name: str) -> list[dict]:
	return visits.site_schedule(_contract(name))


# Provider payouts (F234)


@frappe.whitelist(methods=["GET", "POST"])
def payout_statement(
	rental_unit: str, from_date: str, to_date: str, commission_percent: float | None = None
) -> dict:
	if not frappe.has_permission("Rental Unit", "read", rental_unit):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return provider_payouts.statement(rental_unit, from_date, to_date, commission_percent)


@frappe.whitelist(methods=["POST"])
def create_payout(
	rental_unit: str, from_date: str, to_date: str, commission_percent: float | None = None
) -> dict:
	require_staff()
	return {"name": provider_payouts.create(rental_unit, from_date, to_date, commission_percent)}


@frappe.whitelist(methods=["POST"])
def mark_payout_paid(name: str, paid_on: str | None = None) -> dict:
	require_staff()
	return provider_payouts.mark_paid(name, paid_on)


# Overdue risk (F248)


@frappe.whitelist(methods=["GET", "POST"])
def overdue_risk_for(customer: str) -> dict:
	require_staff()
	return overdue_risk.score(customer)


@frappe.whitelist(methods=["GET", "POST"])
def overdue_risk_ranking(limit: int = 20) -> list[dict]:
	require_staff()
	return overdue_risk.ranking(int(limit or 20))


# Self-billing statements (F054)


@frappe.whitelist(methods=["GET", "POST"])
def payout_list(rental_unit: str | None = None, status: str | None = None) -> list[dict]:
	if not frappe.has_permission("Rental Provider Payout", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return provider_payouts.payouts(rental_unit, status)


@frappe.whitelist(methods=["GET", "POST"])
def payout_document(name: str) -> dict:
	require_staff()
	return provider_payouts.self_billing_statement(name)


@frappe.whitelist(methods=["GET", "POST"])
def my_payout_statements() -> list[dict]:
	"""The signed-in provider's own statements."""
	require_signed_in()
	if frappe.session.user == "Guest":
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return provider_payouts.my_statements(frappe.session.user)


@frappe.whitelist(methods=["GET", "POST"])
def terms_template_list() -> list[dict]:
	if not frappe.has_permission("Rental Terms Template", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_list("Rental Terms Template", fields=["name"], order_by="name", limit_page_length=200)


@frappe.whitelist(methods=["GET", "POST"])
def provider_unit_list() -> list[dict]:
	if not frappe.has_permission("Rental Unit", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_list(
		"Rental Unit",
		filters={"unit_type": "Provider"},
		fields=["name", "unit_name", "commission_percent"],
		order_by="unit_name",
		limit_page_length=200,
	)
