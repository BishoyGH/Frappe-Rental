"""Packages (R053): the rented items plus some extras at one price.

A Rental Package has a fixed price for one Rental Type. Choosing it on an order makes the lines add up to that
price: every line amount is scaled by the same factor and the difference shows as the line's discount. The
included extras are listed on the order (`package_includes`). Mandatory rate card charges and taxes are added on
top as usual. Runs inside `quoting.price_order`, so a change of dates or quantity keeps the package price.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt


def apply(doc, precision: int) -> None:
	if not doc.get("rental_package"):
		doc.package_includes = None
		return
	pkg = frappe.get_cached_doc("Rental Package", doc.rental_package)
	if not pkg.enabled:
		frappe.throw(_("Package {0} is not on offer").format(pkg.name))
	if pkg.rental_type != doc.rental_type:
		frappe.throw(_("Package {0} is for {1}, not {2}").format(pkg.name, pkg.rental_type, doc.rental_type))
	doc.package_includes = "\n".join(f"{row.charge} × {cint(row.qty) or 1}" for row in pkg.extras) or None
	rows = [line for line in doc.lines if flt(line.amount) > 0]
	total = sum(flt(line.amount) for line in rows)
	if not rows or total <= 0:
		return
	price = flt(pkg.price, precision)
	factor, left = price / total, price
	for line in rows[:-1]:
		amount = flt(flt(line.amount) * factor, precision)
		line.discount_amount = flt(flt(line.discount_amount) + flt(line.amount) - amount, precision)
		line.amount, left = amount, flt(left - amount, precision)
	last = rows[-1]
	last.discount_amount = flt(flt(last.discount_amount) + flt(last.amount) - left, precision)
	last.amount = left
