"""Booking split and merge for staff (F015).

Only draft and held bookings can be changed this way, because a confirmed booking is a submitted document (its
order, invoice and deposit would have to follow; that goes through amendment). Both tools keep the customer, type,
company, currency and dates, re-price both sides, and stay inside one savepoint so a clash leaves everything as it
was. A held booking keeps its hold: the new half is held too, and the units are released and re-reserved in turn.

* ``split(booking, rows)``: move the lines with those row numbers into a new booking.
* ``merge(target, source)``: move every line of ``source`` into ``target`` and mark ``source`` Cancelled.
"""

import frappe
from frappe import _

from frappe_rental.services.core import lifecycle

DOCTYPE = "Rental Booking"
HEADER = (
	"customer",
	"contact",
	"rental_type",
	"location",
	"source",
	"company",
	"cost_center",
	"currency",
	"price_list",
	"from_datetime",
	"to_datetime",
	"all_day",
	"guests",
	"contract",
	"taxes_and_charges",
)
LINE = ("rental_item", "rental_unit", "qty", "group_label", "from_datetime", "to_datetime", "discount_pct")
EDITABLE = ("Draft", "Hold")


def _editable(doc) -> None:
	if doc.docstatus != 0 or doc.status not in EDITABLE:
		frappe.throw(_("Only draft or held bookings can be split or merged"))


def _copy_line(line) -> dict:
	return {f: line.get(f) for f in LINE if line.get(f) not in (None, "")}


def split(doc, rows: list[int]) -> dict:
	_editable(doc)
	rows = sorted({int(r) for r in rows or []})
	have = {line.idx for line in doc.lines}
	if not rows or not set(rows) <= have:
		frappe.throw(_("Choose which lines to move"))
	if len(rows) == len(have):
		frappe.throw(_("Leave at least one line on this booking"))
	moved = [_copy_line(line) for line in doc.lines if line.idx in rows]
	held = doc.status == "Hold"
	frappe.db.savepoint("rental_split")
	try:
		doc.set("lines", [line for line in doc.lines if line.idx not in rows])
		for i, line in enumerate(doc.lines, 1):
			line.idx = i
		doc.save()
		new = frappe.get_doc({"doctype": DOCTYPE, **{f: doc.get(f) for f in HEADER}, "lines": moved})
		new.insert()
		if held:
			lifecycle.place_hold(new)
	except Exception:
		frappe.db.rollback(save_point="rental_split")
		raise
	return {"booking": doc.name, "new_booking": new.name}


def merge(target, source) -> dict:
	_editable(target)
	_editable(source)
	if target.name == source.name:
		frappe.throw(_("Choose a different booking to merge"))
	for field in ("customer", "rental_type", "company", "currency", "from_datetime", "to_datetime"):
		if str(target.get(field)) != str(source.get(field)):
			frappe.throw(
				_("Bookings can only be merged when {0} is the same").format(_(field.replace("_", " ")))
			)
	moved = [_copy_line(line) for line in source.lines]
	frappe.db.savepoint("rental_merge")
	try:
		if source.status == "Hold":
			lifecycle.cancel(source)  # releases the source's units before the target reserves them
		else:
			source.db_set("status", "Cancelled")  # a draft holds nothing; keep it for the record
		for line in moved:
			target.append("lines", line)
		target.save()
	except Exception:
		frappe.db.rollback(save_point="rental_merge")
		raise
	return {"booking": target.name, "merged": source.name}
