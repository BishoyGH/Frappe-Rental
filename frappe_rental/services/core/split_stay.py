"""Split stay (F014) and item swap (F046): change the unit, or the item, of a confirmed booking mid-stay.

``move`` ends the line's reservation on its current unit at ``at`` and reserves the rest of the stay on the new
unit, without rebooking: the booking, its order and its invoices stay as they are. ``swap`` does the same with a
unit of another item of the same rental type, then prices the remaining period on both items and settles the
difference: an upgrade queues an ``Upgrade`` charge on the next invoice; a downgrade adds the difference to the
customer's credit (ledger kind ``Adjustment``). Each change is recorded once as a Rental Stay Change.

Both take the unit locks in name order and check the new unit's availability before touching anything, so a
clash leaves the booking untouched.
"""

import frappe
from frappe import _
from frappe.utils import flt, get_datetime, now_datetime

from frappe_rental.services.billing import billable_events
from frappe_rental.services.core import availability, credit
from frappe_rental.services.core import booking as booking_service

BOOKING = "Rental Booking"
CHANGE = "Rental Stay Change"


def _line(doc, row: int):
	line = next((ln for ln in doc.lines if ln.idx == int(row)), None)
	if not line:
		frappe.throw(_("Row {0} does not exist on {1}").format(row, doc.name))
	return line


def _window(doc, line):
	return get_datetime(line.from_datetime or doc.from_datetime), get_datetime(
		line.to_datetime or doc.to_datetime
	)


def _check(doc) -> None:
	if not frappe.has_permission(BOOKING, "write", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if doc.docstatus != 1:
		frappe.throw(_("Only a confirmed booking can change unit mid-stay"))


def _reserve_rest(doc, line, new_unit: str, at) -> None:
	"""Close the line's cache row at ``at`` and open the rest of the stay on ``new_unit``."""
	start, end = _window(doc, line)
	old_unit = line.rental_unit
	availability.lock_unit(min(old_unit, new_unit))
	availability.lock_unit(max(old_unit, new_unit))
	source = (BOOKING, doc.name)
	if not availability.is_available(new_unit, at, end, line.qty, doc.rental_type, [source], locking=True):
		frappe.throw(
			_("Unit {0} is not available from {1}").format(new_unit, at), availability.UnavailableError
		)
	rows = frappe.get_all(
		"Rental Availability Cache",
		filters={
			"source_doctype": BOOKING,
			"source_name": doc.name,
			"source_row": line.name,
			"rental_unit": old_unit,
		},
		pluck="name",
	)
	if not rows:
		frappe.throw(_("The booking holds no reservation on {0}").format(old_unit))
	frappe.db.set_value(
		"Rental Availability Cache",
		rows[0],
		"busy_to",
		availability.busy_window(start, at, doc.rental_type)[1],
	)
	availability._insert(
		new_unit, *availability.busy_window(at, end, doc.rental_type), line.qty, *source, line.name
	)
	line.db_set("rental_unit", new_unit, update_modified=False)
	for so_item in frappe.get_all(
		"Sales Order Item", filters={"rental_booking_line": line.name, "docstatus": ["<", 2]}, pluck="name"
	):
		frappe.db.set_value("Sales Order Item", so_item, "rental_unit", new_unit, update_modified=False)


def _record(doc, line, kind, at, reason, **extra):
	change = frappe.get_doc(
		{
			"doctype": CHANGE,
			"rental_booking": doc.name,
			"booking_line": line.name,
			"kind": kind,
			"effective": at,
			"reason": reason,
			**extra,
		}
	)
	change.flags.ignore_permissions = True  # the booking's write permission was checked by the caller
	change.insert()
	return change


def _at(doc, line, at):
	at = get_datetime(at) if at else now_datetime()
	start, end = _window(doc, line)
	if not start < at < end:
		frappe.throw(_("The change must fall inside the stay, after it starts and before it ends"))
	return at


def move(booking: str, row: int, to_unit: str, at=None, reason: str | None = None) -> dict:
	doc = frappe.get_doc(BOOKING, booking)
	_check(doc)
	line = _line(doc, row)
	if not line.rental_unit or line.rental_unit == to_unit:
		frappe.throw(_("Choose a different unit"))
	if frappe.db.get_value("Rental Unit", to_unit, "rental_item") != line.rental_item:
		frappe.throw(
			_("{0} is not a unit of {1}; use an upgrade to change the item").format(to_unit, line.rental_item)
		)
	at = _at(doc, line, at)
	frappe.db.savepoint("rental_move")
	try:
		old = line.rental_unit
		_reserve_rest(doc, line, to_unit, at)
		change = _record(
			doc,
			line,
			"Move",
			at,
			reason,
			from_unit=old,
			to_unit=to_unit,
			from_item=line.rental_item,
			to_item=line.rental_item,
		)
	except Exception:
		frappe.db.rollback(save_point="rental_move")
		raise
	doc.add_comment("Info", _("Guest moved from {0} to {1} on {2}").format(old, to_unit, at))
	return {"change": change.name, "from_unit": old, "to_unit": to_unit}


def _remaining_total(doc, line, item: str, at, end) -> float:
	"""Net price of ``item`` for [at, end] under the booking's own pricing rules (nothing is saved)."""
	tmp = frappe.new_doc(BOOKING)
	for f in (
		"customer",
		"rental_type",
		"company",
		"currency",
		"price_list",
		"taxes_and_charges",
		"coupon_code",
	):
		tmp.set(f, doc.get(f))
	tmp.from_datetime, tmp.to_datetime = at, end
	tmp.append("lines", {"rental_item": item, "qty": line.qty})
	booking_service.apply_pricing(tmp)
	return flt(tmp.net_total)


def quote_swap(booking: str, row: int, new_item: str, at=None) -> dict:
	doc = frappe.get_doc(BOOKING, booking)
	if not frappe.has_permission(BOOKING, "read", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	line = _line(doc, row)
	at = _at(doc, line, at)
	_start, end = _window(doc, line)
	old = _remaining_total(doc, line, line.rental_item, at, end)
	new = _remaining_total(doc, line, new_item, at, end)
	return {
		"old_total": old,
		"new_total": new,
		"difference": flt(new - old, 2),
		"from": line.rental_item,
		"to": new_item,
	}


def swap(
	booking: str, row: int, new_item: str, to_unit: str | None = None, at=None, reason: str | None = None
) -> dict:
	doc = frappe.get_doc(BOOKING, booking)
	_check(doc)
	line = _line(doc, row)
	if new_item == line.rental_item:
		frappe.throw(_("Choose a different item"))
	if frappe.db.get_value("Rental Item", new_item, "rental_type") != doc.rental_type:
		frappe.throw(_("{0} is not a {1}").format(new_item, doc.rental_type))
	at = _at(doc, line, at)
	_start, end = _window(doc, line)
	if not to_unit:
		free = availability.free_units(new_item, at, end, line.qty, doc.rental_type, (BOOKING, doc.name))
		if not free:
			frappe.throw(
				_("No free unit of {0} for the rest of the stay").format(new_item),
				availability.UnavailableError,
			)
		to_unit = free[0]
	elif frappe.db.get_value("Rental Unit", to_unit, "rental_item") != new_item:
		frappe.throw(_("{0} is not a unit of {1}").format(to_unit, new_item))
	amount = quote_swap(booking, row, new_item, at)["difference"]
	old_unit, old_item = line.rental_unit, line.rental_item
	frappe.db.savepoint("rental_swap")
	try:
		_reserve_rest(doc, line, to_unit, at)
		line.db_set("rental_item", new_item, update_modified=False)
		change = _record(
			doc,
			line,
			"Swap",
			at,
			reason,
			from_unit=old_unit,
			to_unit=to_unit,
			from_item=old_item,
			to_item=new_item,
			amount=amount,
		)
		if amount > 0:
			event = billable_events.add(
				doc.name,
				"Upgrade",
				amount,
				_("Upgrade from {0} to {1}").format(old_item, new_item),
				source=change,
			)
			change.db_set("billable_event", event)
		elif amount < 0:
			entry = credit.add(
				doc.customer,
				-amount,
				"Adjustment",
				change,
				_("Downgrade from {0} to {1} on {2}").format(old_item, new_item, doc.name),
			)
			change.db_set("credit_entry", entry)
	except Exception:
		frappe.db.rollback(save_point="rental_swap")
		raise
	doc.add_comment(
		"Info", _("{0} changed to {1} from {2}; difference {3}").format(old_item, new_item, at, amount)
	)
	return {"change": change.name, "to_unit": to_unit, "amount": amount}


def history(booking: str) -> list[dict]:
	if not frappe.has_permission(BOOKING, "read", booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_all(
		CHANGE,
		filters={"rental_booking": booking},
		fields=[
			"name",
			"kind",
			"effective",
			"from_unit",
			"to_unit",
			"from_item",
			"to_item",
			"amount",
			"reason",
		],
		order_by="effective asc",
	)
