"""Which ERPNext Item, income account and cost center a Rental Order bills to (R043)."""

import frappe
from frappe import _

from frappe_rental.services.core import rental_item


def service_item(code: str) -> str:
	"""A non-stock service Item with this code, created the first time it is needed."""
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": rental_item._item_group(),
				"stock_uom": rental_item._stock_uom(),
				"is_stock_item": 0,
				"is_sales_item": 1,
			}
		).insert(ignore_permissions=True)  # system-made service item for a charge or event type
	return code


def item_code(order, line) -> str:
	"""The line's Rental Item's Item, else the Rental Type's rent Item (a line supplied after signing)."""
	code = line.rental_item and frappe.db.get_value("Rental Item", line.rental_item, "item_code")
	code = code or frappe.db.get_value("Rental Type", order.rental_type, "rent_item")
	if not code:
		frappe.throw(
			_("Row {0}: choose a Rental Item with an Item, or set the Rent Item on {1}").format(
				line.idx, order.rental_type
			)
		)
	return code


def income_account(order) -> str | None:
	account = rental_item.income_account(order.rental_type)
	if account and frappe.db.get_value("Account", account, "company") == order.company:
		return account
	return None


def label(line) -> str:
	"""A short name for the line on invoices and in the schedule."""
	what = line.rental_item or line.model or line.kind or _("Rental")
	extra = line.rental_unit or (line.kind if line.rental_item and line.kind else "")
	return f"{what} {extra}".strip()
