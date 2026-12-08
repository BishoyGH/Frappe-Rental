"""Spare parts and consumables stock (F221)."""

import frappe

from frappe_rental.permissions import require_staff
from frappe_rental.services.machines import spare_parts


@frappe.whitelist(methods=["GET", "POST"])
def levels(warehouse: str | None = None, only_low: int = 0) -> list[dict]:
	require_staff()
	return spare_parts.low_stock(warehouse) if int(only_low or 0) else spare_parts.stock_levels(warehouse)
