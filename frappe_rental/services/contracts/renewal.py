"""Renewal and termination (T44, D7 lifecycle): notice, auto-renew with indexation, ending, fees.

Daily `run(today)`:
1. Notice: when `today` reaches end - notice_period_days, emit `contract_notice` once per term; a
   contract that does not auto-renew moves to Ending.
2. Expiry: after the end date an auto-renewing contract is renewed (`renew`), any other one Ends;
   both release the old term's allocations, and Ended contracts emit `contract_ended`.
`renew` copies the contract into the next term (`renewal_of`), raises rates by `indexation_percent`
(allocation rate overrides and the billing plan's period amount), keeps the signed terms text and
the signature (the original agreement allows the renewal), re-reserves allocations and emits
`contract_renewed`.
`terminate` records the reason and charges `early_termination_fee` as a contract-level Billable
Event when it ends before the minimum term (or always, when no minimum term is set).
`closure_checklist` lists what is still open: units out, planned billing rows, deposits held and
pending charges.
"""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, getdate, nowdate

from frappe_rental.services.billing import billable_events
from frappe_rental.services.contracts import allocations, contracts
from frappe_rental.services.core.handover import units_out
from frappe_rental.services.operations import events
from frappe_rental.services.setup import isolate

RUNNING = ("Active", "Ending")


def run(today=None) -> dict:
	today = getdate(today or nowdate())
	done = {"notice": [], "renewed": [], "ended": []}
	for name in frappe.get_all(
		"Rental Contract",
		filters={"status": ["in", RUNNING], "open_ended": 0},
		pluck="name",
		order_by="end_date",
	):
		isolate.call(f"renewal {name}", _run_one, name, today, done)
	return done


def _run_one(name: str, today, done: dict) -> None:
	doc = frappe.get_doc("Rental Contract", name)
	end = getdate(doc.end_date)
	if today > end:
		if doc.auto_renew:
			done["renewed"].append(renew(doc))
		else:
			_end(doc)
			done["ended"].append(name)
		return
	if doc.notice_period_days and today >= add_days(end, -doc.notice_period_days):
		if events.emit("contract_notice", doc, key=str(end)):
			done["notice"].append(name)
		if not doc.auto_renew and doc.status == "Active":
			contracts.transition(doc, "Ending")


def _end(doc) -> None:
	if doc.status == "Active":
		contracts.transition(doc, "Ending")
	allocations.release_all(doc)
	contracts.transition(doc, "Ended")
	events.emit("contract_ended", doc)


def _terms(doc, term_months=None, indexation_percent=None) -> tuple:
	"""(start, end, months, indexation percent) of the next term, with optional overrides."""
	months = int(term_months) if term_months is not None else (doc.renewal_term_months or 12)
	if months < 1 or months > 120:
		frappe.throw(_("The renewal term must be between 1 and 120 months"))
	pct = flt(doc.indexation_percent if indexation_percent is None else indexation_percent)
	if not -50 <= pct <= 100:
		frappe.throw(_("Indexation must be between -50 and 100 percent"))
	start = add_days(doc.end_date, 1)
	return start, add_days(add_months(start, months), -1), months, pct


PRICE_FIELDS = ("rate_override", "included_allowance", "overage_rate")


def _prices(prices) -> dict:
	"""F302: new prices typed in at renewal, {allocation row name or "contract": {field: value}}, checked."""
	out = {}
	for key, fields in (prices or {}).items():
		for field, value in (fields or {}).items():
			if value in (None, ""):
				continue
			if field not in PRICE_FIELDS:
				frappe.throw(_("{0} cannot be changed at renewal").format(field))
			if flt(value) < 0:
				frappe.throw(_("Prices cannot be negative"))
			out.setdefault(key, {})[field] = flt(value)
	return out


def preview(doc, term_months=None, indexation_percent=None, prices=None) -> dict:
	"""Side by side view of the current and the proposed term. Changes nothing (F231, F302).

	Rows with a ``row`` and ``field`` can be edited: send them back as ``prices`` to renew with those values."""
	start, end, months, pct = _terms(doc, term_months, indexation_percent)
	typed = _prices(prices)
	factor = 1 + pct / 100
	changes = [
		{"label": _("Start date"), "current": str(doc.start_date), "proposed": str(start)},
		{"label": _("End date"), "current": str(doc.end_date), "proposed": str(end)},
		{"label": _("Term (months)"), "current": doc.renewal_term_months, "proposed": months},
		{"label": _("Indexation (%)"), "current": flt(doc.indexation_percent), "proposed": pct},
	]
	for row in doc.billing_plan or []:
		if flt(row.period_amount):
			changes.append(
				{
					"label": _("{0} billing amount").format(row.frequency),
					"current": flt(row.period_amount),
					"proposed": flt(row.period_amount * factor, 2),
				}
			)
	for field, label in (
		("included_allowance", _("Allowance")),
		("overage_rate", _("Over-use rate")),
	):
		if flt(doc.get(field)):
			proposed = typed.get("contract", {}).get(field, flt(doc.get(field)))
			changes.append(
				{
					"label": label,
					"current": flt(doc.get(field)),
					"proposed": proposed,
					"row": "contract",
					"field": field,
				}
			)
	for row in doc.allocations or []:
		if row.status not in ("Reserved", "Active"):
			continue
		who = row.rental_unit or row.rental_item
		for field, label, index in (
			("rate_override", _("Rent for {0}"), True),
			("included_allowance", _("Allowance for {0}"), False),
			("overage_rate", _("Over-use rate for {0}"), False),
		):
			if not flt(row.get(field)):
				continue
			default = flt(row.get(field) * factor, 2) if index else flt(row.get(field))
			changes.append(
				{
					"label": label.format(who),
					"current": flt(row.get(field)),
					"proposed": typed.get(row.name, {}).get(field, default),
					"row": row.name,
					"field": field,
				}
			)
	return {
		"contract": doc.name,
		"customer": doc.customer,
		"signed_by": doc.signed_by,
		"changes": changes,
		"already_renewed": frappe.db.get_value("Rental Contract", {"renewal_of": doc.name}),
	}


def renew(doc, term_months=None, indexation_percent=None, prices=None) -> str:
	"""Create the next term. Safe to run twice: an existing renewal is returned. ``prices`` (F302) sets new rent,
	allowance or over-use rates per allocation row (or "contract") instead of the indexed ones."""
	existing = frappe.db.get_value("Rental Contract", {"renewal_of": doc.name})
	if existing:
		return existing
	start, end, months, pct = _terms(doc, term_months, indexation_percent)
	factor = 1 + pct / 100
	typed = _prices(prices)
	old_names = {r.idx: r.name for r in doc.allocations}
	new = frappe.copy_doc(doc)
	new.update(
		{
			"renewal_of": doc.name,
			"start_date": start,
			"end_date": end,
			"renewal_term_months": months,
			"indexation_percent": pct,
			"status": "Draft",
			"erpnext_contract": None,
			"amendments": [],
			"terminated_on": None,
			"termination_reason": None,
		}
	)
	for row in new.allocations:
		row.from_date, row.to_date = None, None
		row.capacity_used = 0
		if flt(row.rate_override):
			row.rate_override = flt(row.rate_override * factor, 2)
		for field, value in typed.get(old_names.get(row.idx), {}).items():
			row.set(field, value)
	for field, value in typed.get("contract", {}).items():
		new.set(field, value)
	new.allocations = [r for r in new.allocations if r.status in ("Reserved", "Active")]
	new.visits = []  # the renewal plans its own visits on activation
	for row in new.billing_plan:
		if flt(row.period_amount):
			row.period_amount = flt(row.period_amount * factor, 2)
	new.flags.ignore_permissions = True  # renewal allowed by the signed agreement
	new.insert()
	if typed:
		new.add_comment(
			"Info", _("New prices set at renewal of {0}: {1}").format(doc.name, frappe.as_json(typed))
		)
	allocations.release_all(doc)
	doc.flags.amending = True
	if doc.status == "Active":
		contracts.transition(doc, "Ending")
	contracts.transition(doc, "Renewed")
	# carry the signature: the renewal clause of the signed agreement covers the new term
	new.db_set({"status": "Awaiting Signature", "signed_by": doc.signed_by, "signed_on": doc.signed_on})
	new.reload()
	contracts.activate(new, doc.signed_by, countersigned_by=doc.countersigned_by)
	events.emit("contract_renewed", new)
	return new.name


def terminate(doc, reason: str, on=None) -> str | None:
	"""Terminate early and charge the fee. Returns the fee event, if any."""
	on = getdate(on or nowdate())
	event = None
	if flt(doc.early_termination_fee):
		min_end = add_months(doc.start_date, doc.minimum_term_months) if doc.minimum_term_months else None
		if not min_end or on < getdate(min_end):
			event = billable_events.add(
				None,
				"Termination fee",
				doc.early_termination_fee,
				description=_("Early termination of {0}").format(doc.name),
				source=doc,
				event_date=on,
				contract=doc.name,
			)
	contracts.terminate(doc, reason, on)
	return event


def bookings(contract: str) -> list[str]:
	return frappe.get_all(
		"Rental Booking", filters={"rental_contract": contract, "docstatus": 1}, pluck="name"
	)


def closure_checklist(doc) -> dict:
	names = bookings(doc.name)
	return {
		"units_out": sorted({u for b in names for u in units_out(b)}),
		"planned_billing_rows": frappe.db.count(
			"Rental Billing Schedule",
			{"parenttype": "Rental Booking", "parent": ["in", names or [""]], "status": "Planned"},
		),
		"deposits_held": [
			d.name
			for d in frappe.get_all(
				"Rental Deposit",
				filters={"rental_booking": ["in", names or [""]]},
				fields=["name", "balance_held"],
			)
			if flt(d.balance_held) > 0
		],
		"pending_charges": sorted(
			set(
				frappe.get_all(
					"Rental Billable Event",
					filters={"status": "Pending", "rental_contract": doc.name},
					pluck="name",
				)
			)
			| set(
				frappe.get_all(
					"Rental Billable Event",
					filters={"status": "Pending", "rental_booking": ["in", names or [""]]},
					pluck="name",
				)
			)
		),
	}
