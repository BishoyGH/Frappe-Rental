"""Approval requests for amounts over a limit (F175).

Staff without approval rights ask for a Refund, Discount or Write-off above the limit; a Rental Manager or
Admin other than the requester approves or rejects it (an Admin may decide their own). Every step is an event
(``approval_requested``, ``approval_decided``). An approved request is tied to one reference document and an
amount: ``is_approved`` tells the action it covers, and ``consume`` marks it Used so one approval cannot
authorise a second refund. Deposit refunds above ``refund_approval_threshold`` already use this (``deposits.refund``
accepts a covering approval in place of the approver role). A booking whose manual discount is above
``discount_approval_limit`` percent is refused on save until a covering Discount approval exists (``enforce_discount``),
and the write-off wizard clears a balance above ``write_off_limit`` only with a covering Write-off approval for that
invoice, which it uses up (``write_off.write_off``).
"""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from frappe_rental.services.operations import events

DOCTYPE = "Rental Approval Request"
KINDS = ("Refund", "Discount", "Write-off")
APPROVERS = {"Rental Admin", "Rental Manager", "System Manager"}
LIMIT_FIELDS = {
	"Refund": "refund_approval_threshold",
	"Write-off": "write_off_limit",
	"Discount": "discount_approval_limit",
}


def limit(kind: str) -> float:
	field = LIMIT_FIELDS.get(kind)
	return flt(frappe.db.get_single_value("Rental Settings", field)) if field else 0.0


def is_approver(roles=None) -> bool:
	return frappe.session.user == "Administrator" or bool(APPROVERS & set(roles or frappe.get_roles()))


def needs_approval(kind: str, amount, roles=None) -> bool:
	"""True when ``amount`` is over the limit and the user has no approver role. No limit set, no approval."""
	top = limit(kind)
	return top > 0 and flt(amount) > top and not is_approver(roles)


def enforce_discount(doc) -> None:
	"""Refuse a booking whose largest line discount is over the limit unless an approver's OK covers it."""
	top = limit("Discount")
	if top <= 0 or is_approver():
		return
	worst = max((flt(line.discount_pct) for line in doc.lines or []), default=0)
	if worst <= top:
		return
	amount = sum(flt(line.discount_amount) for line in doc.lines)
	if not doc.is_new() and is_approved("Discount", amount, "Rental Booking", doc.name):
		return
	frappe.throw(
		_("A discount of {0}% is above the {1}% limit. Ask a manager to approve it first.").format(
			flt(worst), flt(top)
		)
	)


def request(
	kind: str, amount, reason: str, reference_doctype: str | None = None, reference_name: str | None = None
) -> str:
	if kind not in KINDS:
		frappe.throw(_("Choose what needs approval"))
	if flt(amount) <= 0:
		frappe.throw(_("The amount must be more than zero"))
	if not (reason or "").strip():
		frappe.throw(_("Give a reason"))
	if frappe.db.exists(
		DOCTYPE,
		{
			"kind": kind,
			"status": "Pending",
			"reference_doctype": reference_doctype or "",
			"reference_name": reference_name or "",
			"requested_by": frappe.session.user,
		},
	):
		frappe.throw(_("You already have a pending request for this"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"kind": kind,
			"amount": flt(amount),
			"reason": reason.strip(),
			"reference_doctype": reference_doctype or None,
			"reference_name": reference_name or None,
			"requested_by": frappe.session.user,
		}
	)
	doc.insert()
	events.emit("approval_requested", doc)
	return doc.name


def decide(name: str, approve: bool, note: str | None = None) -> dict:
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status != "Pending":
		frappe.throw(_("This request was already {0}").format(_(doc.status)))
	roles = set(frappe.get_roles())
	if not is_approver(roles) or (doc.requested_by == frappe.session.user and "Rental Admin" not in roles):
		frappe.throw(_("Someone else with approval rights must decide this request"), frappe.PermissionError)
	if not approve and not (note or "").strip():
		frappe.throw(_("Say why the request is rejected"))
	doc.status = "Approved" if approve else "Rejected"
	doc.decided_by, doc.decided_on, doc.decision_note = frappe.session.user, now_datetime(), note
	doc.flags.ignore_permissions = True  # the approver's role was checked above
	doc.save()
	events.emit("approval_decided", doc)
	return {"name": doc.name, "status": doc.status}


def is_approved(
	kind: str, amount, reference_doctype: str, reference_name: str, user: str | None = None
) -> str | None:
	"""Name of an Approved request for this reference that covers ``amount`` (made by ``user``), else None."""
	filters = {
		"kind": kind,
		"status": "Approved",
		"reference_doctype": reference_doctype,
		"reference_name": reference_name,
		"amount": [">=", flt(amount)],
		"requested_by": user or frappe.session.user,
	}
	rows = frappe.get_all(DOCTYPE, filters=filters, pluck="name", order_by="creation asc", limit=1)
	return rows[0] if rows else None


def consume(name: str) -> None:
	"""Mark an approval used so it cannot cover a second action."""
	frappe.db.set_value(DOCTYPE, name, "status", "Used", update_modified=False)


def pending() -> list[dict]:
	return listing("Pending")


def listing(status: str = "Pending") -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		filters={"status": status},
		fields=[
			"name",
			"kind",
			"status",
			"amount",
			"reason",
			"reference_doctype",
			"reference_name",
			"requested_by",
			"decided_by",
			"decision_note",
			"creation",
		],
		order_by="creation asc" if status == "Pending" else "modified desc",
		limit=200,
	)
