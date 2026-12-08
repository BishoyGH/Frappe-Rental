"""Package deals (F029): the rented items plus some extras at one price.

A Rental Package belongs to one rental type and carries a fixed ``price`` and a list of included extras. Picking it
on a booking (``rental_package``) makes the booking's lines add up to that price: ``apply`` scales every line
amount by the same factor (the difference shows as the line's discount) and lists each included extra as a zero
price charge, so the guest and the invoice show what is in the bundle. Mandatory rate card charges and taxes are
added on top as usual. Because the scaling runs inside ``apply_pricing`` it is redone whenever the booking is
saved, so changing dates or quantity keeps the package price.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt

DOCTYPE = "Rental Package"


def check(doc) -> frappe._dict | None:
	if not doc.get("rental_package"):
		return None
	pkg = frappe.get_cached_doc(DOCTYPE, doc.rental_package)
	if not pkg.enabled:
		frappe.throw(_("Package {0} is not on offer").format(pkg.name))
	if pkg.rental_type != doc.rental_type:
		frappe.throw(_("Package {0} is for {1}, not {2}").format(pkg.name, pkg.rental_type, doc.rental_type))
	return pkg


def apply(doc, precision: int) -> list[dict]:
	"""Scale the lines to the package price. Returns zero price charge rows for the included extras."""
	pkg = check(doc)
	if not pkg or not doc.lines:
		return []
	total = sum(flt(line.amount) for line in doc.lines)
	price = flt(pkg.price, precision)
	if total > 0:
		factor = price / total
		left = price
		for line in doc.lines[:-1]:
			amount = flt(flt(line.amount) * factor, precision)
			line.discount_amount = flt(flt(line.discount_amount) + flt(line.amount) - amount, precision)
			line.amount, left = amount, flt(left - amount, precision)
		last = doc.lines[-1]
		last.discount_amount = flt(flt(last.discount_amount) + flt(last.amount) - left, precision)
		last.amount = left
	return [
		{
			"charge": row.charge,
			"description": _("Included: {0} × {1}").format(row.charge, cint(row.qty) or 1),
			"amount": 0,
		}
		for row in pkg.extras
	]


def listing(rental_type: str | None = None) -> list[dict]:
	filters = {"rental_type": rental_type} if rental_type else {}
	rows = frappe.get_list(
		DOCTYPE,
		filters=filters,
		fields=["name", "package_name", "enabled", "rental_type", "price", "description"],
		order_by="package_name asc",
		limit=200,
	)
	for row in rows:
		row["extras"] = frappe.get_all(
			"Rental Package Extra",
			filters={"parent": row["name"], "parenttype": DOCTYPE},
			fields=["charge", "qty"],
			order_by="idx",
		)
	return rows


def save(values: dict) -> str:
	name = (values.get("package_name") or "").strip()
	if not name:
		frappe.throw(_("Give the package a name"))
	if flt(values.get("price")) <= 0:
		frappe.throw(_("The package price must be more than zero"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"package_name": name,
			"rental_type": values.get("rental_type"),
			"price": flt(values.get("price")),
			"description": values.get("description") or None,
			"enabled": 1,
			"extras": [
				{"charge": e["charge"], "qty": cint(e.get("qty")) or 1}
				for e in values.get("extras") or []
				if e.get("charge")
			],
		}
	)
	doc.insert()
	return doc.name
