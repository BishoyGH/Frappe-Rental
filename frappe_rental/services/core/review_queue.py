"""One queue for everything waiting on a manager, with bulk approve and bulk edit (F334).

Four kinds of pending item are gathered: contract amendments, customer renewal requests, flagged meter
readings and refund, discount or write-off approvals. ``decide_many`` approves or rejects a selection; each
item goes through its own service (so every rule and event of the single path still applies) inside its own
savepoint, so one that fails does not stop the others. ``set_renewal_term`` edits the term of several
renewal requests at once. Nothing is decided for a person without the rights: the services check them.
"""

import frappe
from frappe import _

from frappe_rental.services.contracts import amendment_requests, approvals, renewal_requests
from frappe_rental.services.machines import metering

KINDS = ("amendment", "renewal", "meter", "approval")
MAX_ITEMS = 100


def _rows() -> list[dict]:
	out = []
	for r in amendment_requests.pending() if _readable("Rental Amendment Request") else []:
		out.append(
			{
				"kind": "amendment",
				"name": r.name,
				"summary": r.reason,
				"contract": r.rental_contract,
				"customer": r.customer,
				"by": r.requested_by,
				"when": r.creation,
			}
		)
	for r in renewal_requests.listing() if _readable(renewal_requests.DOCTYPE) else []:
		out.append(
			{
				"kind": "renewal",
				"name": r.name,
				"summary": _("Renew for {0} months").format(r.term_months)
				if r.term_months
				else _("Renew for the usual term"),
				"contract": r.rental_contract,
				"customer": r.customer,
				"by": r.requested_by,
				"when": r.creation,
				"term_months": r.term_months,
				"note": r.note,
			}
		)
	for r in metering.review_queue() if _readable("Rental Meter Reading") else []:
		out.append(
			{
				"kind": "meter",
				"name": r.name,
				"summary": _("{0}: reading {1} {2} ({3})").format(
					r.meter or r.rental_unit, r.reading, r.meter_unit or "", r.review_reason or ""
				),
				"contract": frappe.db.get_value("Rental Booking", r.rental_booking, "rental_contract"),
				"customer": None,
				"by": None,
				"when": r.read_on,
				"photo": r.photo,
			}
		)
	for r in approvals.pending() if _readable(approvals.DOCTYPE) else []:
		out.append(
			{
				"kind": "approval",
				"name": r.name,
				"summary": f"{_(r.kind)} {r.amount}: {r.reason}",
				"contract": None,
				"customer": None,
				"by": r.requested_by,
				"when": r.creation,
			}
		)
	return sorted(out, key=lambda r: str(r["when"] or ""))


def _readable(doctype: str) -> bool:
	return bool(frappe.has_permission(doctype, "read"))


def queue(kind: str | None = None) -> dict:
	if kind and kind not in KINDS:
		frappe.throw(_("Unknown kind of request"))
	rows = [r for r in _rows() if not kind or r["kind"] == kind]
	counts = {k: 0 for k in KINDS}
	for r in _rows() if kind else rows:
		counts[r["kind"]] += 1
	return {"rows": rows, "counts": counts, "can_decide": approvals.is_approver()}


def _decide_one(kind: str, name: str, approve: bool, note: str | None) -> None:
	if kind == "amendment":
		amendment_requests.decide(name, approve, note)
	elif kind == "renewal":
		renewal_requests.decide(name, approve, note)
	elif kind == "meter":
		metering.review(name, approve)
	elif kind == "approval":
		approvals.decide(name, approve, note)
	else:
		frappe.throw(_("Unknown kind of request"))


def decide_many(items: list[dict], approve: bool, note: str | None = None) -> dict:
	"""``items`` is ``[{"kind", "name"}]``. Returns ``{"done": n, "failed": [{"kind", "name", "error"}]}``."""
	if not isinstance(items, list) or not items:
		frappe.throw(_("Pick at least one request"))
	if len(items) > MAX_ITEMS:
		frappe.throw(_("Decide at most {0} requests at once").format(MAX_ITEMS))
	if not approve and not (note or "").strip():
		frappe.throw(_("Say why the requests are rejected"))
	done, failed = 0, []
	seen = set()
	for item in items:
		kind, name = (item or {}).get("kind"), (item or {}).get("name")
		if (kind, name) in seen:
			continue  # a repeated item is decided once
		seen.add((kind, name))
		frappe.db.savepoint("rental_queue")
		try:
			_decide_one(kind, name, approve, note)
			done += 1
		except Exception as e:
			frappe.db.rollback(save_point="rental_queue")
			failed.append({"kind": kind, "name": name, "error": (e.args[0] if e.args else str(e))})
	return {"done": done, "failed": failed}


def set_renewal_term(names: list[str], term_months) -> dict:
	"""Bulk edit: the same term on several pending renewal requests."""
	if not names:
		frappe.throw(_("Pick at least one request"))
	if len(names) > MAX_ITEMS:
		frappe.throw(_("Edit at most {0} requests at once").format(MAX_ITEMS))
	return {"updated": renewal_requests.bulk_term(names, term_months)}
