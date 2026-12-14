"""Helpers for the alert, automation and approval tests: staff users, their unread alerts, and an order to alert on."""

import frappe
from frappe.utils import add_to_date, now_datetime, random_string

from frappe_rental.tests.order_fixtures import OrderCase


def staff_user(role: str) -> str:
	email = f"t38-{random_string(6)}@example.com".lower()
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": "T38",
			"send_welcome_email": 0,
			"roles": [{"role": role}],
		}
	).insert(ignore_permissions=True)  # test fixture
	return email


def unread(user: str, name: str) -> list[str]:
	return frappe.get_all(
		"Notification Log", filters={"for_user": user, "document_name": name}, pluck="subject"
	)


def active():
	"""A Rental Order worth 300 to raise events on."""
	OrderCase.setUpClass()
	case = OrderCase()
	rtype = case.make_type()
	item, _ = case.make_item(rtype, case.make_card())
	start = add_to_date(now_datetime(), days=2)
	return case.make_order(rtype, start, add_to_date(start, days=3), [{"rental_item": item}])
