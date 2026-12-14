"""Rental Order (R040): validation, defaults and the state machine.

One document replaces the legacy booking and contract. Status moves only through `lifecycle`:

  Draft -> Hold -> Confirmed -> Active -> Completed       Cancelled can follow any state but the last two.
  Hold -> Draft when the hold expires.

The Desk form shows the order tab (what, when, price), a billing tab (frequency, schedule, deposit) and a
contract tab (terms, signature, renewal). A type that is not a contract simply leaves the last tab empty.
"""

import frappe
from frappe import _
from frappe.utils import flt, get_datetime

from frappe_rental.services.contracts import terms
from frappe_rental.services.core import pricing, stay_rules, tax_rules
from frappe_rental.services.orders import quoting, schedule

TRANSITIONS = {
	"Draft": {"Hold", "Confirmed", "Cancelled"},
	"Hold": {"Draft", "Confirmed", "Cancelled"},
	"Confirmed": {"Active", "Completed", "Cancelled"},
	"Active": {"Completed", "Cancelled"},
	"Completed": set(),
	"Cancelled": set(),
}
LIVE = ("Hold", "Confirmed", "Active")
BILLED = ("Confirmed", "Active")
TYPE_UNIT_TO_PRICING = {"Night": "Day"}
FREQUENCIES = {"Week": "Weekly", "Month": "Monthly", "Quarter": "Quarterly", "Year": "Yearly"}


def moment(value, label: str):
	try:
		result = get_datetime(value) if value else None
	except (ValueError, TypeError, OverflowError):
		result = None
	if not result:
		frappe.throw(_("{0} is not a valid date and time").format(label))
	return result


def validate(doc) -> None:
	rtype = frappe.get_cached_doc("Rental Type", doc.rental_type)
	_check_status_change(doc)
	_defaults(doc, rtype)
	_validate_period(doc, rtype)
	for line in doc.lines:
		_validate_line(doc, line, rtype)
	stay_rules.validate_order(doc, rtype)
	quoting.price_order(doc)
	if doc.status in BILLED:
		schedule.rebuild(doc)


def _check_status_change(doc) -> None:
	before = doc.get_doc_before_save()
	if doc.is_new():
		doc.status = "Draft"
	elif before and before.status != doc.status and not doc.flags.status_change:
		frappe.throw(_("Use the buttons on the order to change its status"))


def set_status(doc, new: str) -> None:
	"""Change the status if the state machine allows it; the caller saves."""
	if new == doc.status:
		return
	if new not in TRANSITIONS.get(doc.status, ()):
		frappe.throw(_("An order that is {0} cannot become {1}").format(_(doc.status), _(new)))
	doc.status = new
	doc.flags.status_change = True


def _defaults(doc, rtype) -> None:
	settings = frappe.get_cached_doc("Rental Settings")
	if doc.location and not doc.company:
		doc.company = frappe.db.get_value("Location", doc.location, "rental_company")
	doc.company = doc.company or settings.default_company
	if doc.location and not doc.cost_center:
		doc.cost_center = frappe.db.get_value("Location", doc.location, "rental_cost_center")
	if not doc.currency and doc.company:
		doc.currency = frappe.get_cached_value("Company", doc.company, "default_currency")
	doc.price_list = doc.price_list or settings.default_price_list
	tax_rules.apply(doc, rtype.tax_template)
	if doc.is_new():
		_billing_defaults(doc, rtype)
		doc.cancellation_policy = doc.cancellation_policy or rtype.cancellation_policy
		doc.terms_template = doc.terms_template or terms.template_for(doc.rental_type)
	if doc.open_ended:
		doc.end_datetime = None
		if doc.billing_frequency == "One-off":
			frappe.throw(_("An open-ended order needs a billing frequency, for example Monthly"))


def _billing_defaults(doc, rtype) -> None:
	"""The type decides how its orders are billed: recurring from the type, else its plan row."""
	if doc.billing_frequency not in (None, "", "One-off"):
		return
	if rtype.recurring_billing:
		doc.billing_frequency = FREQUENCIES.get(rtype.billing_period, "Monthly")
		return
	plan = (rtype.get("billing_plan") or [None])[0]
	if plan and plan.frequency in ("Weekly", "Monthly", "Quarterly", "Yearly"):
		doc.billing_frequency = plan.frequency
		if plan.timing in ("In advance", "In arrears", "At confirmation"):
			doc.billing_timing = plan.timing
		doc.payment_terms_template = doc.payment_terms_template or plan.payment_terms_template


def _validate_period(doc, rtype) -> None:
	start = moment(doc.start_datetime, _("Start"))
	if doc.open_ended:
		return
	if moment(doc.end_datetime, _("End")) <= start:
		frappe.throw(_("End must be after Start"))
	if not (flt(rtype.min_duration) or flt(rtype.max_duration)):
		return
	unit = TYPE_UNIT_TO_PRICING.get(rtype.time_unit, rtype.time_unit)
	first, last = pricing.local_range({"from_datetime": doc.start_datetime, "to_datetime": doc.end_datetime})
	duration = pricing.billable_units(unit, first, last, {}, "Pro-rata")
	if flt(rtype.min_duration) and duration < flt(rtype.min_duration):
		frappe.throw(
			_("Minimum duration for {0} is {1} {2}").format(
				doc.rental_type, rtype.min_duration, rtype.time_unit
			)
		)
	if flt(rtype.max_duration) and duration > flt(rtype.max_duration):
		frappe.throw(
			_("Maximum duration for {0} is {1} {2}").format(
				doc.rental_type, rtype.max_duration, rtype.time_unit
			)
		)


def _validate_line(doc, line, rtype) -> None:
	line.row_key = line.row_key or frappe.generate_hash(length=10)
	line.qty = flt(line.qty) or 1
	if line.qty <= 0:
		frappe.throw(_("Row {0}: quantity must be positive").format(line.idx))
	if line.qty != 1 and not (rtype.allow_quantity or rtype.identification_mode == "Pooled"):
		frappe.throw(_("Row {0}: {1} does not allow quantities above 1").format(line.idx, doc.rental_type))
	if line.rental_unit and not line.rental_item:
		line.rental_item = frappe.db.get_value("Rental Unit", line.rental_unit, "rental_item")
	if line.rental_item:
		item_type = frappe.db.get_value("Rental Item", line.rental_item, "rental_type")
		if item_type != doc.rental_type:
			frappe.throw(
				_("Row {0}: {1} is a {2}, not a {3}").format(
					line.idx, line.rental_item, item_type, doc.rental_type
				)
			)
	if line.rental_unit:
		unit_item = frappe.db.get_value("Rental Unit", line.rental_unit, "rental_item")
		if unit_item != line.rental_item:
			frappe.throw(_("Row {0}: unit {1} belongs to {2}").format(line.idx, line.rental_unit, unit_item))
	_validate_request(line)
	if (
		line.from_datetime
		and line.to_datetime
		and get_datetime(line.to_datetime) <= get_datetime(line.from_datetime)
	):
		frappe.throw(_("Row {0}: To must be after From").format(line.idx))
	if not doc.open_ended and line.to_datetime and doc.end_datetime:
		if get_datetime(line.to_datetime) > get_datetime(doc.end_datetime):
			frappe.throw(_("Row {0}: dates must fall inside the order period").format(line.idx))


def _validate_request(line) -> None:
	"""A line supplied after signing: asked for by kind or model, filled by a unit later (R046)."""
	if line.request_status:
		if line.rental_unit:
			line.request_status = "Assigned"
		elif line.request_status == "Assigned":
			frappe.throw(_("Row {0}: an assigned line needs a unit").format(line.idx))
		if not (line.rental_item or line.kind or line.model):
			frappe.throw(_("Row {0}: say what is asked for: an item, a kind or a model").format(line.idx))
	elif not line.rental_item:
		frappe.throw(_("Row {0}: choose a Rental Item").format(line.idx))
