"""My bookings portal (T37): what a signed-in customer sees and may do with their own bookings.

Customers have no desk permissions on any rental doctype. Every call resolves the booking through
``checkout.own_booking`` (the booking's customer must be one the user acts for; anything else looks like
"not found") and then reads or acts as Administrator inside ``checkout._as_system``. Nothing here accepts
a document name for anything but the booking, and invoices and contracts are only reachable through
that booking's own links.

Change: a held or draft booking can move to new dates (re-priced, re-checked for availability). A
confirmed booking cannot be edited by the customer; it can be cancelled under its policy, with the
refund shown first, and booked again.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt

from frappe_rental.services import booking as booking_service
from frappe_rental.services import cancellation, checkout, lifecycle, timeline, timesheets
from frappe_rental.services.reviews import REVIEWABLE


def listing(start: int = 0, page_length: int = 20) -> dict:
	customers = checkout.my_customers()
	if not customers:
		return {"rows": [], "total": 0}
	filters = {"customer": ["in", customers], "docstatus": ["<", 2]}
	with checkout._as_system():  # row filter above is the permission check
		rows = frappe.get_all(
			"Rental Booking",
			filters=filters,
			fields=["name", "status", "docstatus", "from_datetime", "to_datetime", "currency", "grand_total"],
			order_by="from_datetime desc",
			start=cint(start),
			page_length=max(1, min(cint(page_length) or 20, 100)),
		)
		for row in rows:
			item = frappe.db.get_value("Rental Booking Line", {"parent": row.name}, "rental_item")
			row["item_name"] = item and frappe.db.get_value("Rental Item", item, "item_name")
		total = frappe.db.count("Rental Booking", filters)
	return {"rows": rows, "total": total}


def booking_invoices(doc) -> list[dict]:
	"""Submitted invoices that carry this booking, directly or as a consolidated line."""
	direct = frappe.get_all(
		"Sales Invoice", filters={"rental_booking": doc.name, "docstatus": 1}, pluck="name"
	)
	lines = frappe.get_all(
		"Sales Invoice Item",
		filters={"rental_booking": doc.name, "parenttype": "Sales Invoice"},
		pluck="parent",
	)
	names = sorted(set(direct) | set(lines))
	if not names:
		return []
	rows = frappe.get_all(
		"Sales Invoice",
		filters={"name": ["in", names], "docstatus": 1, "customer": doc.customer},
		fields=[
			"name",
			"posting_date",
			"due_date",
			"grand_total",
			"outstanding_amount",
			"is_return",
			"currency",
		],
		order_by="posting_date asc",
	)
	return [{**r, "paid": flt(r.outstanding_amount) <= 0} for r in rows]


def documents_index(limit: int = 100) -> list[dict]:
	"""Every invoice and signed contract of the customer's bookings in one list (F085), newest first.

	Each row carries the ``booking`` so the SPA can reuse ``download(booking, kind, ref)``.
	"""
	customers = checkout.my_customers()
	if not customers:
		return []
	out = []
	with checkout._as_system():  # bookings are filtered to the customer's own just below
		names = frappe.get_all(
			"Rental Booking",
			filters={"customer": ["in", customers], "docstatus": 1},
			pluck="name",
			order_by="creation desc",
			limit=max(1, min(cint(limit) or 100, 200)),
		)
		for name in names:
			doc = frappe.get_doc("Rental Booking", name)
			invoices = booking_invoices(doc)
			by_name = {i["name"]: i for i in invoices}
			for d in _documents(doc, invoices):
				row = by_name.get(d["ref"], {})
				out.append(
					{
						**d,
						"booking": name,
						"date": row.get("posting_date"),
						"amount": row.get("grand_total"),
						"outstanding": row.get("outstanding_amount"),
						"currency": row.get("currency"),
					}
				)
	return out


def _documents(doc, invoices: list[dict]) -> list[dict]:
	out = [{"kind": "invoice", "ref": i["name"], "label": i["name"]} for i in invoices]
	contract = doc.get("rental_contract")
	if contract and frappe.db.get_value("Rental Contract", contract, "signed_pdf"):
		out.append({"kind": "contract", "ref": contract, "label": _("Signed contract {0}").format(contract)})
	return out


def _can(doc) -> dict:
	held = doc.docstatus == 0 and doc.status == "Hold"
	confirmed = doc.docstatus == 1 and doc.status == "Confirmed"
	return {"change": held, "cancel": held or confirmed}


def _review(doc) -> dict | None:
	"""The customer's own review of this booking (F072), if they left one."""
	return frappe.db.get_value(
		"Rental Review",
		{"booking": doc.name},
		["name", "rating", "title", "comment", "status", "reply"],
		as_dict=True,
	)


def detail(name: str) -> dict:
	doc = checkout.own_booking(name)
	with checkout._as_system():
		summary = checkout.booking_summary(doc)
		invoices = booking_invoices(doc)
		payments = frappe.get_all(
			"Rental Payment",
			filters={"rental_booking": name},
			fields=["name", "purpose", "status", "amount", "currency", "paid_on", "creation"],
			order_by="creation desc",
		)
		documents = _documents(doc, invoices)
		plan = _payment_plan(name)
		hours = timesheets.hours_lines([name])
	can = _can(doc)
	review = _review(doc)
	return {
		**summary,
		"review": review,
		"can_review": doc.docstatus == 1 and doc.status in REVIEWABLE and not review,
		"invoices": invoices,
		"payments": payments,
		"payment_plan": plan,
		"hours": hours,
		"documents": documents,
		"balance_due": sum(flt(i["outstanding_amount"]) for i in invoices if not i["is_return"]),
		"can_change": can["change"],
		"can_cancel": can["cancel"],
	}


def _payment_plan(booking: str) -> dict | None:
	"""The instalment plan on my booking, read-only (F059 portal view). Caller has checked ownership."""
	name = frappe.db.get_value("Rental Payment Plan", {"booking": booking, "status": ["!=", "Cancelled"]})
	if not name:
		return None
	plan = frappe.get_doc("Rental Payment Plan", name)
	return {
		"status": plan.status,
		"total": flt(plan.total),
		"paid": flt(plan.paid),
		"balance": flt(plan.balance),
		"instalments": [
			{"idx": r.idx, "due_date": r.due_date, "amount": flt(r.amount), "status": r.status}
			for r in plan.instalments
		],
	}


def change(name: str, from_datetime, to_datetime) -> dict:
	doc = checkout.own_booking(name)
	if not _can(doc)["change"]:
		frappe.throw(_("Only a held booking can be changed. Cancel and book again instead."))
	with checkout._as_system():  # the customer's own held booking (own_booking above)
		timeline.move_booking(doc, from_datetime, to_datetime)
		doc.reload()
		booking_service.apply_pricing(doc)
		doc.save()
	return detail(name)


def cancel_preview(name: str) -> dict:
	doc = checkout.own_booking(name)
	if not _can(doc)["cancel"]:
		frappe.throw(_("This booking can no longer be cancelled online"))
	if doc.docstatus == 0:
		return {"policy": None, "kept": 0, "refund": 0, "fee": 0, "held": True}
	with checkout._as_system():
		return cancellation.preview(doc, by="customer")


def cancel(name: str) -> dict:
	doc = checkout.own_booking(name)
	if not _can(doc)["cancel"]:
		frappe.throw(_("This booking can no longer be cancelled online"))
	with checkout._as_system():  # the customer's own booking, cancelled under its policy
		if doc.docstatus == 1:
			result = cancellation.cancel(doc, by="customer")
		else:
			lifecycle.cancel(doc)
			result = {"kept": 0, "refund": 0}
	return {**detail(name), "cancellation": result}


def download(name: str, kind: str, ref: str) -> None:
	"""Put the PDF of one of this booking's documents on the response."""
	doc = checkout.own_booking(name)
	with checkout._as_system():
		if kind == "invoice":
			allowed = {i["name"] for i in booking_invoices(doc)}
			if ref not in allowed:
				frappe.throw(_("Document not found"), frappe.DoesNotExistError)
			content, filename = frappe.get_print("Sales Invoice", ref, as_pdf=True), f"{ref}.pdf"
		elif kind == "contract":
			if ref != doc.get("rental_contract"):
				frappe.throw(_("Document not found"), frappe.DoesNotExistError)
			url = frappe.db.get_value("Rental Contract", ref, "signed_pdf")
			if not url:
				frappe.throw(_("Document not found"), frappe.DoesNotExistError)
			file = frappe.get_doc("File", {"file_url": url})
			content, filename = file.get_content(), file.file_name
		else:
			frappe.throw(_("Document not found"), frappe.DoesNotExistError)
	frappe.local.response.filename = filename
	frappe.local.response.filecontent = content
	frappe.local.response.type = "pdf"


def calendar_invite(name: str) -> dict:
	"""An ICS file for one of my bookings (F119)."""
	from frappe_rental.services import booking_ics

	doc = checkout.own_booking(name)
	return {
		"filename": f"{doc.name}.ics",
		"content": booking_ics.booking_ics(doc, _("Rental {0}").format(doc.name)),
	}


def extension_quote(name: str, to_datetime) -> dict:
	"""What it would cost to keep a confirmed or running booking longer, and whether the units stay free (F087).

	Nothing is saved. The price is the new total for the longer period minus the current total.
	"""
	from frappe.utils import get_datetime

	from frappe_rental.services import availability

	doc = checkout.own_booking(name)
	if doc.docstatus != 1 or doc.status not in ("Confirmed", "Checked Out"):
		frappe.throw(_("Only a confirmed or running booking can be extended"))
	new_end = get_datetime(to_datetime)
	if new_end <= get_datetime(doc.to_datetime):
		frappe.throw(_("The new end must be after the current end"))
	with checkout._as_system():  # the customer's own booking (own_booking above); nothing is saved
		draft = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": doc.customer,
				"rental_type": doc.rental_type,
				"location": doc.get("location"),
				"coupon_code": doc.get("coupon_code"),
				"from_datetime": doc.from_datetime,
				"to_datetime": new_end,
				"lines": [
					{"rental_item": ln.rental_item, "rental_unit": ln.rental_unit, "qty": ln.qty}
					for ln in doc.lines
				],
			}
		)
		booking_service.validate_booking(draft)
		booking_service.apply_pricing(draft)
		free = all(
			availability.is_available(
				ln.rental_unit,
				doc.to_datetime,
				new_end,
				flt(ln.qty) or 1,
				doc.rental_type,
				exclude=("Rental Booking", doc.name),
			)
			for ln in doc.lines
			if ln.rental_unit
		)
	return {
		"currency": doc.currency,
		"current_total": flt(doc.grand_total),
		"new_total": flt(draft.grand_total),
		"extra": flt(draft.grand_total) - flt(doc.grand_total),
		"available": bool(free),
	}
