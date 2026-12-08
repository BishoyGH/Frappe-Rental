"""Spare parts used on a visit (F258, builds on T45): stock issue and one charge per visit.

A Rental Visit Part lists an item, quantity and warehouse against a booking (and optionally the
Timesheet of the visit). `issue` takes the stock out through an ERPNext Stock Entry (Material Issue)
and queues the parts as a Billable Event of type Parts at the item's selling rate, so they join the
booking's next invoice. Each part is issued and billed once (the event's source is the part); parts
attached to a Timesheet are issued when it is submitted.
"""

import frappe
from frappe import _
from frappe.utils import flt, nowdate

from frappe_rental.services.billing import billable_events

DOCTYPE = "Rental Visit Part"


def _rate(item_code: str) -> float:
	rate = frappe.db.get_value(
		"Item Price", {"item_code": item_code, "selling": 1}, "price_list_rate", order_by="creation desc"
	)
	return flt(rate or frappe.db.get_value("Item", item_code, "standard_rate"))


def add(
	booking, item_code, qty=1, warehouse=None, timesheet=None, visit_date=None, ignore_permissions=False
) -> str:
	if flt(qty) <= 0:
		frappe.throw(_("Quantity must be more than zero"))
	if not frappe.db.get_value("Item", item_code, "is_stock_item"):
		frappe.throw(_("{0} is not a stock item").format(item_code))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_booking": booking,
			"item_code": item_code,
			"qty": flt(qty),
			"warehouse": warehouse,
			"timesheet": timesheet,
			"visit_date": visit_date or nowdate(),
			"rate": _rate(item_code),
		}
	)
	doc.insert(ignore_permissions=ignore_permissions)
	return doc.name


def issue_stock(company: str, rows: list[dict], remarks: str):
	"""Take stock out with one submitted Material Issue Stock Entry (shared with cleaning supplies, F325)."""
	entry = frappe.get_doc(
		{
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Issue",
			"purpose": "Material Issue",
			"company": company,
			"remarks": remarks,
			"items": rows,
		}
	)
	entry.flags.ignore_permissions = True  # issued by a permission-checked visit action
	entry.insert()
	entry.submit()
	return entry


def issue(name: str) -> dict:
	"""Issue the stock and queue the charge. Safe to run twice."""
	part = frappe.get_doc(DOCTYPE, name)
	if part.status == "Cancelled":
		frappe.throw(_("This part line is cancelled"))
	if part.status == "Issued":
		return {"name": name, "stock_entry": part.stock_entry, "billable_event": part.billable_event}
	frappe.db.get_value(DOCTYPE, name, "name", for_update=True)  # one issuer at a time
	booking = frappe.db.get_value(
		"Rental Booking", part.rental_booking, ["company", "cost_center"], as_dict=True
	)
	warehouse = part.warehouse or frappe.db.get_value(
		"Item Default", {"parent": part.item_code, "company": booking.company}, "default_warehouse"
	)
	if not warehouse:
		frappe.throw(_("Choose the warehouse for {0}").format(part.item_code))
	entry = issue_stock(
		booking.company,
		[{"item_code": part.item_code, "qty": part.qty, "s_warehouse": warehouse}],
		_("Parts used on {0}").format(part.rental_booking),
	)
	event = None
	amount = flt(part.qty) * flt(part.rate or _rate(part.item_code))
	if amount > 0:
		event = billable_events.add(
			part.rental_booking,
			"Parts",
			amount,
			_("Parts used: {0} x {1}").format(part.item_code, flt(part.qty)),
			source=part,
			event_date=part.visit_date,
		)
	part.db_set(
		{"status": "Issued", "stock_entry": entry.name, "billable_event": event, "warehouse": warehouse}
	)
	return {"name": name, "stock_entry": entry.name, "billable_event": event}


def cancel(name: str) -> None:
	part = frappe.get_doc(DOCTYPE, name)
	if part.status != "Pending":
		frappe.throw(_("Only a part line that is not issued can be cancelled"))
	part.db_set("status", "Cancelled")


def for_booking(booking: str) -> list[dict]:
	return frappe.get_all(
		DOCTYPE,
		filters={"rental_booking": booking, "status": ["!=", "Cancelled"]},
		fields=[
			"name",
			"item_code",
			"qty",
			"warehouse",
			"rate",
			"status",
			"visit_date",
			"timesheet",
			"stock_entry",
		],
		order_by="creation asc",
	)


def on_timesheet_submit(doc, method=None) -> None:
	for name in frappe.get_all(DOCTYPE, filters={"timesheet": doc.name, "status": "Pending"}, pluck="name"):
		issue(name)
