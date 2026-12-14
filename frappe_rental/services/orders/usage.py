"""Extra use charges (R041): what a line costs once the meter passes the included amount.

`overage_amount` is pure maths on top of `rate_card.overage_charge`; `charge_overage` queues the result as a
Billable Event that waits for a manager's approval before it joins the next invoice (R044).
"""

import frappe
from frappe import _
from frappe.utils import flt

from frappe_rental.services.billing import billable_events
from frappe_rental.services.core import rate_card
from frappe_rental.services.orders import lines, quoting


def overage_amount(order, line, used_qty: float) -> float:
	"""The charge for `used_qty` units of use. Included use is free; the rest is priced per unit, or by the
	rate card's graduated tiers when the line has no price of its own."""
	prec = quoting.precision()
	over = max(flt(used_qty) - flt(line.included_qty), 0)
	if not over:
		return 0.0
	if flt(line.overage_rate):
		return flt(over * flt(line.overage_rate), prec)
	card = quoting.card_for(order, line)
	tiers = (card or {}).get("overage_tiers") or []
	if tiers:
		return rate_card.overage_charge(tiers, over, prec)
	rate = frappe.db.get_value("Rental Type", order.rental_type, "overage_rate")
	return flt(over * flt(rate), prec)


def charge_overage(order, row_key: str, used_qty: float, period: str) -> str | None:
	"""Queue the extra-use charge for one period, waiting for approval. Once per line and period."""
	line = lines.find(order, row_key)
	amount = overage_amount(order, line, used_qty)
	if amount <= 0:
		return None
	description = _("Extra use {0}: {1} over {2} included ({3})").format(
		line.rental_unit or line.model or line.kind or "",
		flt(used_qty) - flt(line.included_qty),
		flt(line.included_qty),
		period,
	)
	existing = frappe.db.get_value(
		billable_events.DOCTYPE,
		{
			"rental_order": order.name,
			"order_line": row_key,
			"event_type": "Overage",
			"description": description,
		},
	)
	if existing:
		return existing
	return billable_events.add(
		order.name,
		"Overage",
		amount,
		description=description,
		rental_unit=line.rental_unit,
		order_line=row_key,
		approved=0,
	)


def approve(event: str) -> None:
	"""A manager approves an extra-use charge so the next invoice includes it."""
	from frappe_rental.services._common import require_any_role

	require_any_role(("Rental Manager", "Rental Admin", "System Manager"))
	frappe.db.set_value(billable_events.DOCTYPE, event, "approved", 1)
