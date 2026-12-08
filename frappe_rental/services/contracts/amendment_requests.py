"""Contract amendment approval (F232).

An amendment to a signed contract is first asked for as a Rental Amendment Request (Pending). A manager or
admin other than the requester approves it, which applies it through ``contracts.amend`` (re-rendering the
terms and keeping the old text on the amendment row), or rejects it with a note. Every step is an event
(``amendment_requested`` and ``amendment_decided``) so alerts, Notifications and webhooks see it.
"""

import json

import frappe
from frappe import _
from frappe.utils import now_datetime, nowdate

from frappe_rental.services.contracts import contracts
from frappe_rental.services.operations import events

DOCTYPE = "Rental Amendment Request"
APPROVERS = {"Rental Admin", "Rental Manager"}


def request(contract: str, reason: str, changes: dict, effective_date=None) -> str:
	doc = frappe.get_doc("Rental Contract", contract)
	if not frappe.has_permission("Rental Contract", "write", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if doc.status not in ("Active", "Suspended", "Ending"):
		frappe.throw(_("Only a signed, running contract is amended"))
	if not (reason or "").strip():
		frappe.throw(_("Give a reason for the amendment"))
	if not isinstance(changes, dict) or not changes:
		frappe.throw(_("Say what changes"))
	bad = [k for k in changes if k not in contracts.FROZEN]
	if bad:
		frappe.throw(_("These fields are not contract terms: {0}").format(", ".join(bad)))
	req = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_contract": contract,
			"customer": doc.customer,
			"reason": reason.strip(),
			"effective_date": effective_date or nowdate(),
			"changes": json.dumps(changes, default=str),
			"requested_by": frappe.session.user,
		}
	)
	req.insert()
	events.emit("amendment_requested", req)
	return req.name


def _can_decide(req) -> bool:
	roles = set(frappe.get_roles())
	if not roles & APPROVERS:
		return False
	return "Rental Admin" in roles or req.requested_by != frappe.session.user


def decide(name: str, approve: bool, note: str | None = None) -> dict:
	"""Approve (applies the amendment) or reject. A decided request cannot be decided again."""
	req = frappe.get_doc(DOCTYPE, name)
	if req.status != "Pending":
		frappe.throw(_("This request was already {0}").format(_(req.status)))
	if not _can_decide(req):
		frappe.throw(_("Someone else with approval rights must decide this request"), frappe.PermissionError)
	if not approve and not (note or "").strip():
		frappe.throw(_("Say why the request is rejected"))
	if approve:
		contract = frappe.get_doc("Rental Contract", req.rental_contract)
		contract.flags.ignore_permissions = True  # the approver's role was checked above
		contracts.amend(contract, req.reason, req.effective_date, json.loads(req.changes))
	req.status = "Approved" if approve else "Rejected"
	req.decided_by, req.decided_on, req.decision_note = frappe.session.user, now_datetime(), note
	req.flags.ignore_permissions = True
	req.save()
	events.emit("amendment_decided", req)
	return {"name": req.name, "status": req.status}


def pending(contract: str | None = None) -> list[dict]:
	filters = {"status": "Pending"}
	if contract:
		filters["rental_contract"] = contract
	return frappe.get_list(
		DOCTYPE,
		filters=filters,
		fields=[
			"name",
			"rental_contract",
			"customer",
			"reason",
			"effective_date",
			"changes",
			"requested_by",
			"creation",
		],
		order_by="creation asc",
	)


def for_contract(contract: str) -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		filters={"rental_contract": contract},
		fields=[
			"name",
			"status",
			"reason",
			"effective_date",
			"changes",
			"requested_by",
			"decided_by",
			"decided_on",
			"decision_note",
		],
		order_by="creation desc",
	)
