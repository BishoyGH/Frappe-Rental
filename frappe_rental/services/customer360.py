"""Customer 360 (F099): one customer's bookings, contracts, deposits, balance and recent events.

Every list goes through ``frappe.get_list`` so the viewer only sees what their roles allow. The statement is
included only for users who may read invoices.
"""

import frappe
from frappe import _
from frappe.utils import flt

from frappe_rental.services import statement

LIMIT = 20
OPEN_STATUSES = ("Draft", "Hold", "Confirmed", "Checked Out")


def overview(customer: str, limit: int = LIMIT) -> dict:
	limit = max(1, min(int(limit), 100))
	info = frappe.db.get_value(
		"Customer",
		customer,
		["name", "customer_name", "customer_group", "territory", "mobile_no", "email_id"],
		as_dict=True,
	)
	if not info:
		frappe.throw(_("Customer {0} not found").format(customer), frappe.DoesNotExistError)
	if not frappe.has_permission("Customer", "read", customer):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	bookings = frappe.get_list(
		"Rental Booking",
		filters={"customer": customer, "docstatus": ["<", 2]},
		fields=[
			"name",
			"status",
			"rental_type",
			"from_datetime",
			"to_datetime",
			"grand_total",
			"balance",
			"currency",
		],
		order_by="from_datetime desc",
		limit=limit,
	)
	lifetime = frappe.get_list(
		"Rental Booking",
		filters={
			"customer": customer,
			"docstatus": ["<", 2],
			"status": ["not in", ("Cancelled", "No Show", "Draft")],
		},
		fields=["count(name) as bookings", "sum(grand_total) as total"],
	)
	contracts = frappe.get_list(
		"Rental Contract",
		filters={"customer": customer},
		fields=["name", "status", "rental_type", "start_date", "end_date"],
		order_by="modified desc",
		limit=limit,
	)
	deposits = frappe.get_list(
		"Rental Deposit",
		filters={"customer": customer},
		fields=["name", "rental_booking", "status", "balance_held", "currency"],
		order_by="modified desc",
		limit=limit,
	)
	timeline = frappe.get_list(
		"Rental Event Log",
		filters={"customer": customer},
		fields=["name", "event", "reference_doctype", "reference_name", "creation"],
		order_by="creation desc",
		limit=limit,
	)
	account = None
	if frappe.has_permission("Sales Invoice", "read"):
		account = statement.statement(customer)
	return {
		"customer": info,
		"summary": {
			"bookings": int((lifetime[0].bookings if lifetime else 0) or 0),
			"lifetime_value": flt(lifetime[0].total if lifetime else 0, 2),
			"open_bookings": sum(1 for b in bookings if b.status in OPEN_STATUSES),
			"deposits_held": flt(sum(flt(d.balance_held) for d in deposits), 2),
			"outstanding": account["total_outstanding"] if account else None,
		},
		"bookings": bookings,
		"contracts": contracts,
		"deposits": deposits,
		"statement": account,
		"timeline": timeline,
	}
