"""Price change audit log and rollback (F038).

Saving a Rental Rate Card writes one Rental Price Change row for every changed rate value or validity date
(who and when are the row's owner and creation). ``history`` lists them for one card. ``rollback`` puts the old
value of one row back through a normal save, so the rollback is itself logged, and marks the row as rolled
back; running it twice changes nothing. Rows added or removed on a card are not logged or rolled back.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt

LOG = "Rental Price Change"
TRACKED = ("rate", "valid_from", "valid_to")
MAX_ROWS = 500


def _text(value) -> str:
	return "" if value is None else str(value)


def record(card) -> int:
	"""Log the differences between the card as saved before and now. Called from ``on_update``."""
	before = card.get_doc_before_save()
	if not before:
		return 0
	old_rows = {r.name: r for r in before.rates}
	written = 0
	for row in card.rates:
		old = old_rows.get(row.name)
		if old is None:
			continue
		for field in TRACKED:
			old_value, new_value = old.get(field), row.get(field)
			if (
				(flt(old_value) != flt(new_value))
				if field == "rate"
				else (_text(old_value) != _text(new_value))
			):
				frappe.get_doc(
					{
						"doctype": LOG,
						"rate_card": card.name,
						"row_name": row.name,
						"time_unit": row.time_unit,
						"field": field,
						"old_value": _text(old_value),
						"new_value": _text(new_value),
					}
				).insert(
					ignore_permissions=True
				)  # log rows are system written; the card save was permission checked
				written += 1
	return written


def _check(rate_card: str, ptype: str = "read"):
	if not frappe.has_permission("Rental Rate Card", ptype, rate_card):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def history(rate_card: str, limit: int = 100) -> list[dict]:
	_check(rate_card)
	return frappe.get_all(
		LOG,
		filters={"rate_card": rate_card},
		fields=[
			"name",
			"creation as at",
			"owner as user",
			"time_unit",
			"field",
			"old_value",
			"new_value",
			"reverted",
		],
		order_by="creation desc, name desc",
		limit=max(1, min(cint(limit), MAX_ROWS)),
	)


def rollback(rate_card: str, change: str) -> dict:
	"""Restore the old value recorded in ``change``. Returns ``{"restored": 1}`` or 0 if already rolled back."""
	_check(rate_card, "write")
	log = frappe.db.get_value(
		LOG,
		{"name": change, "rate_card": rate_card},
		["name", "row_name", "field", "old_value", "reverted"],
		as_dict=True,
	)
	if not log:
		frappe.throw(_("Price change {0} not found on {1}").format(change, rate_card))
	if log.reverted:
		return {"restored": 0, "rate_card": rate_card}
	card = frappe.get_doc("Rental Rate Card", rate_card)
	row = next((r for r in card.rates if r.name == log.row_name), None)
	if row is None:
		frappe.throw(_("The rate row of this change no longer exists"))
	row.set(log.field, flt(log.old_value) if log.field == "rate" else (log.old_value or None))
	card.save()
	frappe.db.set_value(LOG, log.name, "reverted", 1, update_modified=False)
	return {"restored": 1, "rate_card": rate_card}
