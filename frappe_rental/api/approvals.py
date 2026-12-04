"""Approval requests for refunds, discounts and write-offs over a limit (F175)."""

import frappe
from frappe import _

from frappe_rental.services import approvals


def _staff(perm: str = "read") -> None:
	if not frappe.has_permission(approvals.DOCTYPE, perm):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
def request_approval(
	kind: str,
	amount: float,
	reason: str,
	reference_doctype: str | None = None,
	reference_name: str | None = None,
) -> dict:
	_staff("create")
	return {"name": approvals.request(kind, amount, reason, reference_doctype, reference_name)}


@frappe.whitelist(methods=["GET", "POST"])
def approval_list(status: str = "Pending") -> dict:
	_staff()
	if status not in ("Pending", "Approved", "Rejected", "Used"):
		frappe.throw(_("Unknown status"))
	return {
		"rows": approvals.listing(status),
		"can_decide": approvals.is_approver(),
		"limits": {k: approvals.limit(k) for k in approvals.LIMIT_FIELDS},
	}


@frappe.whitelist(methods=["POST"])
def decide_approval(name: str, approve: int | bool, note: str | None = None) -> dict:
	_staff("write")
	return approvals.decide(name, bool(int(approve)), note)
