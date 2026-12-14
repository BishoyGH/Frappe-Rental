"""Renewal with new prices (R042): a renewed order starts when the old one ends, at the new prices.

`renew` creates and confirms the next order from the old one: the same customer, units and terms, a new
period, and every line's price changed by a percentage or set per line. The old order is untouched and keeps
its own prices to its last day, so the new price starts at renewal and not before. `run` renews the orders
that ask for it (auto-renew on, inside their notice window), once.
"""

import frappe
from dateutil.relativedelta import relativedelta
from frappe import _
from frappe.utils import add_days, flt, get_datetime, getdate, nowdate

from frappe_rental.services.operations import events
from frappe_rental.services.orders import lifecycle, quoting


def _term_months(order, term_months) -> int:
	if term_months:
		return int(term_months)
	if order.renewal_term_months:
		return int(order.renewal_term_months)
	start, end = get_datetime(order.start_datetime), get_datetime(order.end_datetime)
	return max(round((end - start).days / 30.4375), 1)


def _check(order) -> None:
	if not order.end_datetime:
		frappe.throw(_("An open-ended order has no end to renew; change its prices or end it"))
	if order.status not in ("Confirmed", "Active"):
		frappe.throw(_("Only a confirmed or active order can be renewed"))
	if order.renewed_to:
		frappe.throw(_("{0} was already renewed as {1}").format(order.name, order.renewed_to))


def new_rate(line, increase_percent, prices: dict | None) -> float:
	if prices and line.row_key in prices:
		return flt(prices[line.row_key], quoting.precision())
	return flt(flt(line.rate) * (1 + flt(increase_percent) / 100), quoting.precision())


def preview(order, increase_percent=None, prices: dict | None = None) -> list[dict]:
	"""What every line would cost after the change, before anything is created."""
	_check(order)
	pct = order.renewal_increase_percent if increase_percent is None else increase_percent
	return [
		{
			"row_key": line.row_key,
			"line": line.rental_item or line.model or line.kind,
			"old_rate": flt(line.rate),
			"new_rate": new_rate(line, pct, prices),
		}
		for line in order.lines
	]


def renew(order, term_months=None, increase_percent=None, prices: dict | None = None) -> str:
	"""Create and confirm the next order. Returns its name."""
	_check(order)
	pct = order.renewal_increase_percent if increase_percent is None else increase_percent
	start = get_datetime(order.end_datetime)
	end = start + relativedelta(months=_term_months(order, term_months))
	new = frappe.new_doc("Rental Order")
	for field in (
		"customer",
		"rental_type",
		"location",
		"company",
		"cost_center",
		"currency",
		"price_list",
		"taxes_and_charges",
		"billing_frequency",
		"billing_timing",
		"payment_terms_template",
		"terms_template",
		"cancellation_policy",
		"auto_renew",
		"renewal_term_months",
		"renewal_notice_days",
		"renewal_increase_percent",
		"is_signed",
		"signed_on",
		"signed_by",
		"terms",
	):
		new.set(field, order.get(field))
	new.update(
		{"start_datetime": start, "end_datetime": end, "renewed_from": order.name, "deposit_waived": 1}
	)
	for line in order.lines:
		new.append(
			"lines",
			{
				"rental_item": line.rental_item,
				"rental_unit": line.rental_unit,
				"kind": line.kind,
				"model": line.model,
				"qty": line.qty,
				"rate": new_rate(line, pct, prices),
				"price_agreed": 1,
				"discount_pct": line.discount_pct,
				"included_qty": line.included_qty,
				"overage_rate": line.overage_rate,
				"description": line.description,
				"request_status": "Assigned" if line.request_status and line.rental_unit else None,
				# the machine is already out: rent carries on from the renewal date
				"handed_over_on": start if line.request_status and line.rental_unit else None,
			},
		)
	new.flags.ignore_permissions = True  # follows the permitted renewal of the old order
	new.insert()
	lifecycle.confirm(new)
	frappe.db.set_value("Rental Order", order.name, "renewed_to", new.name, update_modified=False)
	events.emit("order_renewed", order, extra={"renewed_to": new.name})
	return new.name


def run(today=None) -> list[str]:
	"""Scheduler (daily): renew the orders that ask for it once they are inside their notice window."""
	today = getdate(today or nowdate())
	made = []
	for name in frappe.get_all(
		"Rental Order",
		filters={
			"auto_renew": 1,
			"status": ["in", ["Confirmed", "Active"]],
			"renewed_to": ["is", "not set"],
			"end_datetime": ["is", "set"],
		},
		pluck="name",
	):
		order = frappe.get_doc("Rental Order", name)
		if getdate(add_days(order.end_datetime, -(order.renewal_notice_days or 0))) > today:
			continue
		frappe.db.savepoint("rental_renewal")
		try:
			made.append(renew(order))
		except Exception:
			frappe.db.rollback(save_point="rental_renewal")
			frappe.log_error(title=_("Rental renewal failed for {0}").format(name))
	return made
