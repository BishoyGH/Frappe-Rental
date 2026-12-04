"""GDPR tools (F172): export and erase one customer's personal data.

``export`` collects what the rental app holds about the customer. ``erase`` anonymises the customer and removes
contacts, addresses and ID documents; invoices, payments and bookings stay (accounting law), but no longer carry a
name, number or note that identifies the person. Erasure is refused while a booking is open, and repeating it is
harmless. Both are limited to System Manager and Rental Manager.
"""

import frappe
from frappe import _

from frappe_rental.services import consent, retention

ROLES = {"System Manager", "Rental Manager"}
OPEN_STATUSES = ("Draft", "Hold", "Confirmed", "Checked Out")
ERASED = "Erased customer"


def _allowed() -> None:
	if not (ROLES & set(frappe.get_roles())):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _customer(name: str):
	if not frappe.db.exists("Customer", name):
		frappe.throw(_("Customer {0} not found").format(name))
	return frappe.get_doc("Customer", name)


def _contacts(customer: str) -> list[str]:
	return frappe.get_all(
		"Dynamic Link",
		filters={"link_doctype": "Customer", "link_name": customer, "parenttype": "Contact"},
		pluck="parent",
	)


def export(customer: str) -> dict:
	_allowed()
	doc = _customer(customer)
	return {
		"customer": {
			"name": doc.name,
			"customer_name": doc.customer_name,
			"email": doc.get("email_id"),
			"mobile": doc.get("mobile_no"),
			"whatsapp": doc.get("rental_whatsapp_number"),
			"preferences": doc.get("rental_preferences"),
		},
		"consent": consent.status(customer),
		"contacts": [
			frappe.db.get_value(
				"Contact", c, ["first_name", "last_name", "email_id", "mobile_no", "phone"], as_dict=True
			)
			for c in _contacts(customer)
		],
		"bookings": frappe.get_all(
			"Rental Booking",
			filters={"customer": customer},
			fields=["name", "status", "from_datetime", "to_datetime", "grand_total", "preferences"],
			order_by="from_datetime",
		),
		"check_ins": frappe.get_all(
			"Rental Check In",
			filters={"customer": customer},
			fields=["name", "rental_booking", "status", "id_type", "id_number", "signed_by", "signed_on"],
		),
		"credit": frappe.get_all(
			"Rental Credit Entry",
			filters={"customer": customer},
			fields=["amount", "kind", "note", "creation"],
		),
		"reviews": frappe.get_all(
			"Rental Review", filters={"customer": customer}, fields=["rating", "title", "comment", "creation"]
		),
	}


def erase(customer: str) -> dict:
	_allowed()
	doc = _customer(customer)
	open_bookings = frappe.get_all(
		"Rental Booking",
		filters={"customer": customer, "status": ["in", OPEN_STATUSES], "docstatus": ["<", 2]},
		pluck="name",
	)
	if open_bookings:
		frappe.throw(
			_("Cannot erase {0}: open bookings {1}").format(customer, ", ".join(open_bookings)),
		)
	done = {"contacts": 0, "check_ins": 0, "reviews": 0}
	for c in _contacts(customer):
		frappe.delete_doc(
			"Contact", c, ignore_permissions=True, force=True
		)  # erasure request, role checked above
		done["contacts"] += 1
	for name in frappe.get_all("Rental Check In", filters={"customer": customer}, pluck="name"):
		retention.purge_check_in(name)
		frappe.db.set_value("Rental Check In", name, {"signed_by": None, "signer_ip": None})
		done["check_ins"] += 1
	for name in frappe.get_all("Rental Review", filters={"customer": customer}, pluck="name"):
		frappe.db.set_value("Rental Review", name, {"title": None, "comment": None})
		done["reviews"] += 1
	for name in frappe.get_all("Rental Booking", filters={"customer": customer}, pluck="name"):
		frappe.db.set_value("Rental Booking", name, "preferences", None, update_modified=False)
	frappe.db.set_value(
		"Customer",
		customer,
		{
			"customer_name": f"{ERASED} {customer}"[:140],
			"email_id": None,
			"mobile_no": None,
			"rental_whatsapp_number": None,
			"rental_preferences": None,
			"rental_whatsapp_opt_in": 0,
			"rental_marketing_consent": 0,
			"disabled": 1,
		},
	)
	doc.add_comment("Info", _("Personal data erased"))
	return {"customer": customer, **done}
