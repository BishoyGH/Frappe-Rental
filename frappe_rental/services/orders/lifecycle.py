"""Rental Order lifecycle (R041): quote, hold, confirm, sign, complete, cancel and expire.

- Quote: saving a Draft prices it (see `quoting`); nothing is reserved.
- Hold: reserves the units and starts the expiry clock (`Rental Settings.hold_expiry_minutes`). The scheduler
  returns an expired hold to Draft and frees the units.
- Confirm: guards run first (hold, deposit paid, signed terms), then the units are reserved, the billing
  schedule is built (on save, in `order.validate`), and any invoice already due is made.
- Complete: the term is over; units are freed. Cancel: see `cancellation`.
Every step is idempotent: reserving replaces the order's earlier rows, releasing twice is a no-op.
"""

import frappe
from frappe import _
from frappe.utils import add_to_date, flt, get_datetime, now_datetime

from frappe_rental.services.contracts import terms
from frappe_rental.services.core import availability, cancellation, deposits
from frappe_rental.services.operations import events
from frappe_rental.services.orders import invoicing, order

SOURCE = "Rental Order"


def hold_minutes() -> int:
	return int(frappe.db.get_single_value("Rental Settings", "hold_expiry_minutes") or 15)


def on_update(doc) -> None:
	"""After every save: reserve what the status says is taken, keep the schedule and deposit in step."""
	if doc.status in order.LIVE:
		availability.reserve_order(doc)
	else:
		availability.release(SOURCE, doc.name)
		if doc.status in ("Cancelled", "Completed"):
			from frappe_rental.services.orders import waitlist

			waitlist.on_release(doc)
	if doc.status != "Cancelled":
		deposits.request(doc)


def on_trash(doc) -> None:
	availability.release(SOURCE, doc.name)


def place_hold(doc) -> None:
	"""Draft -> Hold: reserve the units and start the expiry clock."""
	order.set_status(doc, "Hold")
	doc.hold_expires_on = add_to_date(now_datetime(), minutes=hold_minutes())
	doc.save()  # on_update reserves
	events.emit("order_held", doc, key=str(doc.hold_expires_on))


def confirm(doc) -> None:
	"""Draft or Hold -> Confirmed."""
	rtype = frappe.get_cached_doc("Rental Type", doc.rental_type)
	if doc.status not in ("Draft", "Hold"):
		frappe.throw(_("Only a draft or held order can be confirmed"))
	if rtype.requires_hold and doc.status != "Hold":
		frappe.throw(_("{0} orders must be held before they are confirmed").format(doc.rental_type))
	if doc.status == "Hold" and doc.hold_expires_on and get_datetime(doc.hold_expires_on) < now_datetime():
		frappe.throw(_("The hold expired; place a new hold"))
	if rtype.requires_deposit and flt(doc.deposit_paid) < flt(doc.deposit_required):
		frappe.throw(
			_("A deposit of {0} is required before confirming; {1} is paid").format(
				doc.deposit_required, flt(doc.deposit_paid)
			)
		)
	if rtype.requires_contract and not doc.is_signed:
		frappe.throw(
			_("{0} orders need signed terms before they are confirmed. Record the signature first.").format(
				doc.rental_type
			)
		)
	_freeze_recurring_prices(doc)
	order.set_status(doc, "Confirmed")
	doc.hold_expires_on = None
	doc.flags.confirmed_on = frappe.utils.nowdate()
	render_terms(doc)
	doc.save()  # on_update reserves and builds the schedule
	events.emit("order_confirmed", doc)
	invoicing.invoice_due(doc.name)


def _freeze_recurring_prices(doc) -> None:
	"""A recurring order keeps the price it was confirmed at for every period of its term."""
	if doc.billing_frequency == "One-off":
		return
	for line in doc.lines:
		line.price_agreed = 1


def render_terms(doc) -> None:
	"""Snapshot the terms template into the order. Later edits to the template never change a signed order."""
	if doc.terms or not doc.terms_template:
		return
	customer = frappe.get_doc("Customer", doc.customer).as_dict()
	context = {
		"order": doc.as_dict(),
		"customer": customer,
		"lines": [line.as_dict() for line in doc.lines],
		"deposit": doc.deposit_required,
		"billing": frappe._dict(frequency=doc.billing_frequency, timing=doc.billing_timing),
		"contract": frappe._dict(
			start_date=get_datetime(doc.start_datetime).date(),
			end_date=get_datetime(doc.end_datetime).date() if doc.end_datetime else None,
			name=doc.name,
		),
		"units": [line.rental_unit for line in doc.lines if line.rental_unit],
		"billing_plan": frappe._dict(frequency=doc.billing_frequency),
	}
	doc.terms = terms.render(doc.terms_template, context)["html"]


def sign(doc, signed_by: str | None = None) -> None:
	"""Record the customer's signature on the terms (the contract tab). Idempotent."""
	if doc.is_signed:
		return
	if doc.status in ("Completed", "Cancelled"):
		frappe.throw(_("A {0} order cannot be signed").format(_(doc.status)))
	doc.is_signed = 1
	doc.signed_on = now_datetime()
	doc.signed_by = signed_by or doc.customer_name
	render_terms(doc)
	doc.save()
	events.emit("order_signed", doc)


def complete(doc) -> None:
	"""The term is over: free the units. Planned rows that were never invoiced are skipped."""
	order.set_status(doc, "Completed")
	for row in doc.schedule:
		if row.status == "Planned" and get_datetime(row.period_from) > now_datetime():
			row.status = "Skipped"
	doc.save()  # on_update releases
	events.emit("order_completed", doc)


def cancel(doc, by: str = "customer") -> dict:
	"""Cancel under the policy; free before any unit is assigned. Returns the outcome."""
	return cancellation.cancel(doc, by=by)


def expire_holds(now=None) -> list[str]:
	"""Scheduler job: return expired holds to Draft and free their units. Safe to run twice."""
	names = frappe.get_all(
		SOURCE,
		filters={"status": "Hold", "hold_expires_on": ["<", now or now_datetime()]},
		pluck="name",
	)
	for name in names:
		availability.release(SOURCE, name)
		frappe.db.set_value(SOURCE, name, {"status": "Draft", "hold_expires_on": None})
		frappe.get_doc(SOURCE, name).add_comment("Info", _("Hold expired; units released"))
	return names


def complete_ended(now=None) -> list[str]:
	"""Scheduler job: complete fixed-term orders whose end has passed, once everything is invoiced."""
	done = []
	for name in frappe.get_all(
		SOURCE,
		filters={"status": ["in", ["Confirmed", "Active"]], "end_datetime": ["<", now or now_datetime()]},
		pluck="name",
	):
		doc = frappe.get_doc(SOURCE, name)
		if any(r.status == "Planned" for r in doc.schedule):
			continue  # still to be invoiced
		complete(doc)
		done.append(name)
	return done
