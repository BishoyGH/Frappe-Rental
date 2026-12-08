"""Renewal requests from the portal (F331).

A customer asks to renew a running contract from its page (Rental Renewal Request, Pending). Staff with
approval rights approve it, which creates the next term through ``renewal.renew`` (rates stay as indexed; prices can still be
edited on the new term), or reject it with a note. Asking twice while one is pending
returns the pending one. Events: ``renewal_requested`` and ``renewal_decided``.
"""

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

from frappe_rental.services.contracts import renewal
from frappe_rental.services.operations import events

DOCTYPE = "Rental Renewal Request"
APPROVERS = {"Rental Admin", "Rental Manager"}
RUNNING = ("Active", "Ending")


def can_request(contract) -> bool:
	return (
		contract.status in RUNNING
		and not frappe.db.exists("Rental Contract", {"renewal_of": contract.name})
		and not pending_for(contract.name)
	)


def pending_for(contract: str) -> str | None:
	return frappe.db.get_value(DOCTYPE, {"rental_contract": contract, "status": "Pending"})


def request(contract, term_months=None, note: str | None = None) -> dict:
	"""``contract`` is a Rental Contract document the caller has already checked belongs to the customer."""
	if contract.status not in RUNNING:
		frappe.throw(_("Only a running contract can be renewed"))
	if frappe.db.exists("Rental Contract", {"renewal_of": contract.name}):
		frappe.throw(_("This contract is already renewed"))
	existing = pending_for(contract.name)
	if existing:
		return {"name": existing, "repeat": True}
	months = cint(term_months) or None
	if months is not None and not 1 <= months <= 120:
		frappe.throw(_("The renewal term must be between 1 and 120 months"))
	req = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_contract": contract.name,
			"customer": contract.customer,
			"term_months": months,
			"note": (note or "").strip()[:500],
			"requested_by": frappe.session.user,
		}
	)
	req.flags.ignore_permissions = True  # a portal customer has no desk rights; ownership checked by the API
	req.insert()
	events.emit("renewal_requested", req)
	return {"name": req.name, "repeat": False}


def decide(name: str, approve: bool, note: str | None = None, term_months=None) -> dict:
	req = frappe.get_doc(DOCTYPE, name)
	if req.status != "Pending":
		frappe.throw(_("This request was already {0}").format(_(req.status)))
	if not set(frappe.get_roles()) & APPROVERS:
		frappe.throw(_("Only a manager can decide on a renewal request"), frappe.PermissionError)
	if not approve and not (note or "").strip():
		frappe.throw(_("Say why the request is rejected"))
	if approve:
		contract = frappe.get_doc("Rental Contract", req.rental_contract)
		req.renewal = renewal.renew(contract, cint(term_months) or req.term_months or None)
	req.status = "Approved" if approve else "Rejected"
	req.decided_by, req.decided_on, req.decision_note = frappe.session.user, now_datetime(), note
	req.flags.ignore_permissions = True  # the approver's role was checked above
	req.save()
	events.emit("renewal_decided", req)
	return {"name": req.name, "status": req.status, "renewal": req.renewal}


def bulk_term(names: list[str], term_months) -> int:
	"""F334: set the asked-for term on several pending requests before they are approved."""
	months = cint(term_months)
	if not 1 <= months <= 120:
		frappe.throw(_("The renewal term must be between 1 and 120 months"))
	if not set(frappe.get_roles()) & APPROVERS:
		frappe.throw(_("Only a manager can edit renewal requests"), frappe.PermissionError)
	done = 0
	for n in names:
		if frappe.db.get_value(DOCTYPE, n, "status") == "Pending":
			frappe.db.set_value(DOCTYPE, n, "term_months", months)
			done += 1
	return done


def listing(status: str = "Pending") -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		filters={"status": status},
		fields=[
			"name",
			"rental_contract",
			"customer",
			"term_months",
			"note",
			"requested_by",
			"creation",
			"status",
			"renewal",
			"decision_note",
		],
		order_by="creation asc",
		limit=200,
	)


def for_contract(contract: str) -> list[dict]:
	return frappe.get_all(
		DOCTYPE,
		filters={"rental_contract": contract},
		fields=["name", "status", "term_months", "note", "decision_note", "renewal", "creation"],
		order_by="creation desc",
	)
