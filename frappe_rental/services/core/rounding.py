"""Price rounding rules (F035): round each line's price to a friendly number.

One rule in Rental Settings applies to every booking line after discounts. Rounding goes up or down to the
nearest value; a price of zero stays zero, and a ``.99`` ending never rounds a price below one.
"""

import frappe
from frappe.utils import flt

RULES = {
	"Nearest 1": 1,
	"Nearest 5": 5,
	"Nearest 10": 10,
	"Ends in .99": None,
}


def current_rule() -> str | None:
	return frappe.db.get_single_value("Rental Settings", "price_rounding") or None


def round_amount(value: float, rule: str | None, precision: int = 2) -> float:
	value = flt(value, precision)
	if not rule or rule not in RULES or value <= 0:
		return value
	step = RULES[rule]
	if step:
		return flt(int(value / step + 0.5) * step, precision)
	whole = int(value + 0.5)  # nearest whole number, then step down to x.99
	return flt(max(whole, 1) - 0.01, precision)
