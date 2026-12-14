"""Rental Items are native ERPNext Items with a Rental Type (Phase 3 of the native-first refactor).

An Item is a rental item when its ``rental_type`` custom field is set. These doc_events keep the Item usable
without the stock-item setup the Item form asks for: name the code after the item, fill the mandatory group and
UOM, make it a non-stock service item unless the user chose otherwise, and set the income account of its Rental
Type. Everything is idempotent.
"""

import frappe
from frappe import _

from frappe_rental.services.setup.setup import ITEM_GROUP


def income_account(rental_type: str | None) -> str | None:
	"""Rental Type's income account, else the Rental Settings default."""
	account = rental_type and frappe.db.get_value("Rental Type", rental_type, "income_account")
	return account or frappe.db.get_single_value("Rental Settings", "rental_income_account")


def before_insert(doc, method=None) -> None:
	"""An Item made from just a name and a Rental Type (API, sample data, import): code from the name, not stock."""
	if not doc.get("rental_type") or doc.item_code:
		return
	doc.item_code = doc.item_name
	doc.is_stock_item = 0


def before_validate(doc, method=None) -> None:
	if not doc.get("rental_type"):
		return
	doc.item_group = doc.item_group or _item_group()
	doc.stock_uom = doc.stock_uom or _stock_uom()


def validate(doc, method=None) -> None:
	if not doc.get("rental_type"):
		return
	if not doc.image and doc.get("rental_images"):
		doc.image = doc.rental_images[0].image
	_set_income_account(doc, income_account(doc.rental_type))


def _set_income_account(item, account: str | None) -> None:
	company = frappe.db.get_single_value("Rental Settings", "default_company")
	if not (company and account):
		return
	if frappe.db.get_value("Account", account, "company") != company:
		frappe.throw(_("Income account {0} does not belong to company {1}").format(account, company))
	for row in item.get("item_defaults") or []:
		if row.company == company:
			row.income_account = account
			return
	item.append("item_defaults", {"company": company, "income_account": account})


def _item_group() -> str:
	if frappe.db.exists("Item Group", ITEM_GROUP):
		return ITEM_GROUP
	return frappe.db.get_value("Item Group", {"is_group": 0}, "name") or frappe.db.get_value(
		"Item Group", {"parent_item_group": ["is", "not set"]}, "name"
	)


def _stock_uom() -> str:
	return (
		frappe.db.get_single_value("Stock Settings", "stock_uom")
		or (frappe.db.exists("UOM", "Nos") and "Nos")
		or frappe.db.get_value("UOM", {}, "name")
	)
