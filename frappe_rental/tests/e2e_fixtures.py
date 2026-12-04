"""Data for the Playwright smoke (T18). Run before the browser tests:

    bench --site <site> execute frappe_rental.tests.e2e_fixtures.setup

Idempotent: safe to run on every CI leg and locally.
"""

import frappe

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.setup import create_defaults
from frappe_rental.tests.utils import make_customer

TYPE, CARD, ITEM, CUSTOMER = "E2E Type", "E2E Card", "E2E Camera", "E2E Customer"
KIT_TYPE, KIT = "E2E Kit Type", "E2E Kit"
# Customer booking flow (T35): a published item and a returning customer who can sign in.
SHOP_TYPE, BIKE = "E2E Shop Type", "E2E Bike"
RETURNING_EMAIL, RETURNING_PASSWORD = "e2e-returning@example.com", "E2e-Returning-1"


def setup() -> None:
	company = ensure_setup_complete()
	create_defaults()
	currency = frappe.db.get_value("Company", company, "default_currency")
	if not frappe.db.exists("Rental Rate Card", CARD):
		frappe.get_doc(
			{
				"doctype": "Rental Rate Card",
				"card_name": CARD,
				"currency": currency,
				"rates": [{"time_unit": "Day", "rate": 100}],
			}
		).insert()
	if not frappe.db.exists("Rental Type", TYPE):
		frappe.get_doc(
			{
				"doctype": "Rental Type",
				"type_name": TYPE,
				"mode": "Resource",
				"time_unit": "Day",
				"requires_hold": 1,
			}
		).insert()
	if not frappe.db.exists("Rental Item", {"item_name": ITEM}):
		item = frappe.get_doc(
			{"doctype": "Rental Item", "item_name": ITEM, "rental_type": TYPE, "rate_card": CARD}
		).insert()
		for n in range(1, 4):
			frappe.get_doc(
				{"doctype": "Rental Unit", "unit_name": f"E2E CAM-{n:02}", "rental_item": item.name}
			).insert()
	# Handover specs (T29) use their own type and item: a damaged return blocks its unit, which
	# would change the E2E Type calendar rows.
	if not frappe.db.exists("Rental Type", KIT_TYPE):
		frappe.get_doc(
			{"doctype": "Rental Type", "type_name": KIT_TYPE, "mode": "Resource", "time_unit": "Day"}
		).insert()
	if not frappe.db.exists("Rental Item", {"item_name": KIT}):
		kit = frappe.get_doc(
			{"doctype": "Rental Item", "item_name": KIT, "rental_type": KIT_TYPE, "rate_card": CARD}
		).insert()
		for n in range(1, 11):
			frappe.get_doc(
				{"doctype": "Rental Unit", "unit_name": f"E2E KIT-{n:02}", "rental_item": kit.name}
			).insert()
	make_customer(CUSTOMER)
	_shop(currency)
	_contract()
	_batch_s()
	_batch_t()
	_batch_w()
	frappe.db.commit()


def _shop(currency) -> None:
	if not frappe.db.exists("Rental Type", SHOP_TYPE):
		frappe.get_doc(
			{"doctype": "Rental Type", "type_name": SHOP_TYPE, "mode": "Resource", "time_unit": "Day"}
		).insert()
	if not frappe.db.exists("Rental Charge", {"charge_name": "E2E Helmet"}):
		frappe.get_doc(
			{"doctype": "Rental Charge", "charge_name": "E2E Helmet", "charge_type": "Fixed", "amount": 5}
		).insert()
	card = "E2E Shop Card"
	if not frappe.db.exists("Rental Rate Card", card):
		helmet = frappe.db.get_value("Rental Charge", {"charge_name": "E2E Helmet"})
		frappe.get_doc(
			{
				"doctype": "Rental Rate Card",
				"card_name": card,
				"currency": currency,
				"rates": [{"time_unit": "Day", "rate": 40}],
				"charges": [{"charge": helmet, "is_mandatory": 0}],
			}
		).insert()
	if not frappe.db.exists("Rental Item", {"item_name": BIKE}):
		bike = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": BIKE,
				"rental_type": SHOP_TYPE,
				"rate_card": card,
				"is_published": 1,
			}
		).insert()
		for n in range(1, 31):
			frappe.get_doc(
				{"doctype": "Rental Unit", "unit_name": f"E2E BIKE-{n:02}", "rental_item": bike.name}
			).insert()
	if not frappe.db.exists("User", RETURNING_EMAIL):
		from frappe_rental.services import checkout

		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": RETURNING_EMAIL,
				"first_name": "Robin",
				"last_name": "Returning",
				"user_type": "Website User",
				"send_welcome_email": 0,
				"new_password": RETURNING_PASSWORD,
			}
		).insert()
		checkout._new_customer("Robin Returning", user.name, RETURNING_EMAIL, None)


def _contract() -> None:
	"""An active contract with service levels and one missed visit (contract tabs, batch R)."""
	if frappe.db.exists("Rental Contract", {"customer": CUSTOMER, "sla_credit_percent": 10}):
		return
	from frappe.utils import add_days, nowdate

	from frappe_rental.services import contracts
	from frappe_rental.tests.test_contracts import make_contract

	doc = make_contract(
		customer=CUSTOMER,
		billing_plan=[{"frequency": "Monthly", "period_amount": 1000}],
		sla_response_hours=4,
		sla_resolution_hours=24,
		sla_credit_percent=10,
	)
	contracts.send_for_signature(doc)
	contracts.activate(doc, "Jane")
	doc.reload()
	doc.append(
		"visits",
		{
			"visit_type": "Service request",
			"status": "Done",
			"planned_date": add_days(nowdate(), -5),
			"sla_breached": 1,
		},
	)
	doc.flags.ignore_validate_update_after_submit = True
	doc.save()


def _batch_s() -> None:
	"""A confirmed booking with a time request and a message, an approval request and a failed webhook (batch S)."""
	if frappe.db.exists("Rental Webhook", {"title": "E2E Zapier"}):
		return
	from frappe_rental.services import approvals, booking_messages

	unit = frappe.db.get_value(
		"Rental Unit", {"unit_name": "E2E KIT-10"}, ["name", "rental_item"], as_dict=True
	)
	doc = frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"customer": CUSTOMER,
			"rental_type": KIT_TYPE,
			"company": frappe.db.get_single_value("Rental Settings", "default_company")
			or frappe.db.get_value("Company", {}, "name"),
			"from_datetime": "2028-03-01 10:00:00",
			"to_datetime": "2028-03-03 10:00:00",
			"lines": [{"rental_item": unit.rental_item, "rental_unit": unit.name, "qty": 1}],
		}
	).insert()
	from frappe_rental.services import lifecycle

	lifecycle.place_hold(doc)
	doc.submit()
	frappe.get_doc(
		{
			"doctype": "Rental Time Request",
			"rental_booking": doc.name,
			"customer": CUSTOMER,
			"kind": "Early check-in",
			"requested_time": "2028-03-01 08:00:00",
			"note": "Our flight lands at 6am",
		}
	).insert()
	booking_messages._add(doc, "Customer", "Can we park in front of the building?")
	approvals.request("Refund", 450, "Guest left early because of a plumbing fault")
	hook = frappe.get_doc(
		{
			"doctype": "Rental Webhook",
			"title": "E2E Zapier",
			"url": "https://hooks.zapier.com/hooks/catch/1/e2e/",
			"secret": "e2e",
		}
	).insert()
	row = frappe.get_doc(
		{
			"doctype": "Rental Webhook Delivery",
			"rental_webhook": hook.name,
			"event": "booking_confirmed",
			"status": "Failed",
			"attempts": 1,
			"error": "HTTP 500",
			"payload": "{}",
		}
	)
	row.flags.ignore_permissions = True  # fixture: a failed delivery to show in the log
	row.insert()


def _batch_t() -> None:
	"""A contract waiting for the returning customer's signature (signature pad, batch T)."""
	from frappe_rental.services import checkout, contracts
	from frappe_rental.tests.test_contracts import make_contract

	frappe.set_user(RETURNING_EMAIL)
	try:
		customer = checkout.my_customers()[0]
	finally:
		frappe.set_user("Administrator")
	if frappe.db.exists("Rental Contract", {"customer": customer, "status": "Awaiting Signature"}):
		return
	contracts.send_for_signature(make_contract(customer=customer))


def _batch_w() -> None:
	"""Something for the technician page: an open cleaning task assigned to Administrator and a contract with visits."""
	from frappe_rental.services import contracts
	from frappe_rental.tests.test_contracts import make_contract

	unit = frappe.db.get_value("Rental Unit", {"unit_name": "E2E KIT-10"})
	if unit and not frappe.db.exists(
		"Rental Housekeeping Task", {"rental_unit": unit, "assigned_to": "Administrator"}
	):
		frappe.get_doc(
			{
				"doctype": "Rental Housekeeping Task",
				"rental_unit": unit,
				"task_type": "Cleaning",
				"assigned_to": "Administrator",
			}
		).insert()
	if not frappe.db.exists("Rental Contract Visit", {"status": "Planned"}):
		doc = make_contract(visit_frequency="Quarterly")
		contracts.send_for_signature(doc)
		contracts.activate(doc, "Jane")
