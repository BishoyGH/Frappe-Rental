"""Split billing (F047): one booking, several payers (a company and the employee, a parent and a guest).

A booking may list payers with a share each (adding up to 100%). Every rental Sales Invoice of that booking is then
written once per payer: the invoice made by the normal billing run becomes the first payer's, scaled to their share,
and a draft sibling is made for each other payer with their share. The last payer takes the rounding remainder, so
the siblings add up to the original invoice exactly. Siblings share ``rental_payer_group`` (the first invoice's
name): submitting the first submits the others, and cancelling the first cancels the unpaid ones (a paid one is credited by the booking reversal). Credit notes (returns) are
not split; they go to the first payer. A payer may carry their own reference (a purchase order number) that is
printed in the invoice's PO field.
"""

import frappe
from frappe import _
from frappe.utils import flt

BOOKING = "Rental Booking"


def validate(doc, method=None) -> None:
	"""Booking validation: shares add up to 100% and payers are unique."""
	rows = doc.get("payers") or []
	if not rows:
		return
	seen = set()
	total = 0.0
	for row in rows:
		if row.customer in seen:
			frappe.throw(_("{0} is listed twice as a payer").format(row.customer))
		seen.add(row.customer)
		if flt(row.share_percent) <= 0:
			frappe.throw(_("Row {0}: the share must be more than zero").format(row.idx))
		total += flt(row.share_percent)
	if doc.customer not in seen:
		frappe.throw(_("The booking customer {0} must be one of the payers").format(doc.customer))
	if abs(total - 100) > 0.001:
		frappe.throw(_("Payer shares must add up to 100% (now {0}%)").format(flt(total, 2)))


def payers_of(booking: str) -> list[dict]:
	"""The booking customer first (their invoice is the booking's own and keeps the order link), then the others."""
	customer = frappe.db.get_value(BOOKING, booking, "customer")
	rows = frappe.get_all(
		"Rental Booking Payer",
		filters={"parent": booking, "parenttype": BOOKING},
		fields=["customer", "share_percent", "reference"],
		order_by="idx asc",
	)
	return sorted(rows, key=lambda r: r.customer != customer)


def shares(amount: float, percents: list[float], precision: int = 2) -> list[float]:
	"""Split ``amount`` by percentage; the last part is the remainder, so the parts add up exactly."""
	parts = [flt(amount * p / 100, precision) for p in percents[:-1]]
	parts.append(flt(amount - sum(parts), precision))
	return parts


def _applies(doc) -> list[dict]:
	if doc.get("is_return") or not doc.get("rental_booking") or doc.get("rental_payer_group"):
		return []
	payers = payers_of(doc.rental_booking)
	return payers if len(payers) > 1 else []


def invoice_before_insert(doc, method=None) -> None:
	payers = _applies(doc)
	if not payers:
		return
	percents = [flt(p.share_percent) for p in payers]
	precision = doc.precision("rate", "items") if doc.meta.get_field("items") else 2
	originals = [flt(i.rate) for i in doc.items]
	doc.flags.rental_payer_split = {"payers": payers, "originals": originals, "precision": precision}
	_apply_share(doc, payers[0], [shares(r, percents, precision)[0] for r in originals])


def _apply_share(doc, payer: dict, rates: list[float]) -> None:
	doc.customer = payer.customer
	if payer.reference:
		doc.po_no = payer.reference
	for item, rate in zip(doc.items, rates, strict=True):
		item.rate = rate
	if doc.meta.has_field("rental_payer_share"):
		doc.rental_payer_share = payer.share_percent


def invoice_after_insert(doc, method=None) -> None:
	split = doc.flags.get("rental_payer_split")
	if not split:
		return
	payers, originals, precision = split["payers"], split["originals"], split["precision"]
	percents = [flt(p.share_percent) for p in payers]
	per_item = [shares(r, percents, precision) for r in originals]
	doc.db_set("rental_payer_group", doc.name, update_modified=False)
	for i, payer in enumerate(payers[1:], 1):
		sibling = frappe.copy_doc(doc)
		sibling.rental_booking = doc.rental_booking  # no_copy fields: set the links by hand
		sibling.sales_order = None  # ERPNext checks an order's customer; a sibling has another payer
		sibling.update_stock = 0
		sibling.rental_payer_group = doc.name
		for mine, theirs in zip(doc.items, sibling.items, strict=True):
			for f in ("rental_unit", "rental_booking_line", "rental_booking"):
				theirs.set(f, mine.get(f))
			theirs.sales_order = theirs.so_detail = None
		sibling.flags.rental_payer_split = None
		_apply_share(sibling, payer, [parts[i] for parts in per_item])
		sibling.flags.ignore_permissions = True  # the sibling mirrors an invoice the billing run just made
		sibling.insert()


def invoice_on_submit(doc, method=None) -> None:
	group = doc.get("rental_payer_group")
	if not group or group != doc.name:
		return
	for name in frappe.get_all(
		"Sales Invoice", {"rental_payer_group": group, "name": ["!=", doc.name], "docstatus": 0}, pluck="name"
	):
		sibling = frappe.get_doc("Sales Invoice", name)
		sibling.flags.ignore_permissions = True
		sibling.submit()


def invoice_on_cancel(doc, method=None) -> None:
	group = doc.get("rental_payer_group")
	if not group or group != doc.name:
		return
	for name in frappe.get_all(
		"Sales Invoice",
		{"rental_payer_group": group, "name": ["!=", doc.name], "docstatus": ["<", 2]},
		pluck="name",
	):
		sibling = frappe.get_doc("Sales Invoice", name)
		sibling.flags.ignore_permissions = True
		if sibling.docstatus == 0:
			sibling.delete()
		elif flt(sibling.outstanding_amount) == flt(sibling.rounded_total or sibling.grand_total):
			sibling.cancel()
		# a paid sibling is left for the booking's reversal, which credits it instead


def invoices(booking: str) -> list[dict]:
	"""Each payer's invoices for the booking, with what is still owed."""
	if not frappe.has_permission(BOOKING, "read", booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_all(
		"Sales Invoice",
		filters={"rental_booking": booking, "docstatus": ["<", 2]},
		fields=[
			"name",
			"customer",
			"grand_total",
			"outstanding_amount",
			"rental_payer_group",
			"rental_payer_share",
			"docstatus",
		],
		order_by="creation asc",
	)


def set_payers(booking: str, rows: list[dict]) -> list[dict]:
	"""Replace the payers of a booking (an empty list bills the customer alone). Allowed until the first invoice exists."""
	if not frappe.has_permission(BOOKING, "write", booking):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if frappe.db.exists("Sales Invoice", {"rental_booking": booking, "docstatus": ["<", 2]}):
		frappe.throw(_("The booking has been invoiced; the payers can no longer change"))
	customer = frappe.db.get_value(BOOKING, booking, "customer")
	rows = [
		frappe._dict(
			idx=i,
			customer=r.get("customer"),
			share_percent=flt(r.get("share_percent")),
			reference=(r.get("reference") or "").strip() or None,
		)
		for i, r in enumerate(rows or [], 1)
	]
	if len(rows) == 1:
		frappe.throw(_("Add at least two payers, or leave the list empty"))
	validate(frappe._dict(customer=customer, payers=rows))
	for r in rows:
		if not frappe.db.exists("Customer", r.customer):
			frappe.throw(_("Customer {0} does not exist").format(r.customer))
	frappe.db.delete("Rental Booking Payer", {"parent": booking, "parenttype": BOOKING})
	for r in rows:
		frappe.get_doc(
			{
				"doctype": "Rental Booking Payer",
				"parent": booking,
				"parenttype": BOOKING,
				"parentfield": "payers",
				"idx": r.idx,
				"customer": r.customer,
				"share_percent": r.share_percent,
				"reference": r.reference,
			}
		).db_insert()
	return payers_of(booking)
