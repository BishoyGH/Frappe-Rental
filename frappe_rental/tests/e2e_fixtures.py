"""Data for the Playwright smoke (T18). Run before the browser tests:

    bench --site <site> execute frappe_rental.tests.e2e_fixtures.setup

Idempotent: safe to run on every CI leg and locally.
"""

import frappe

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.setup.setup import create_defaults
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
	_batch_x()
	_batch_y()
	_batch_aa()
	_meters()
	_guarding()
	_cleaning()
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
		from frappe_rental.services.core import checkout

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

	from frappe_rental.services.contracts import contracts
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
	if frappe.db.exists("Webhook", {"request_url": "https://hooks.zapier.com/hooks/catch/1/e2e/"}):
		return
	from frappe_rental.services.contracts import approvals
	from frappe_rental.services.core import booking_messages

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
	from frappe_rental.services.core import lifecycle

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
			"doctype": "Webhook",
			"__newname": "E2E Zapier",
			"webhook_doctype": "Rental Event Log",
			"webhook_docevent": "after_insert",
			"request_url": "https://hooks.zapier.com/hooks/catch/1/e2e/",
			"webhook_secret": "e2e",
		}
	).insert()
	row = frappe.get_doc(
		{
			"doctype": "Webhook Request Log",
			"webhook": hook.name,
			"reference_doctype": "Rental Event Log",
			"reference_document": frappe.db.get_value("Rental Event Log", {}, "name"),
			"url": hook.request_url,
			"error": "HTTP 500",
		}
	)
	row.flags.ignore_permissions = True  # fixture: a failed delivery to show in the log
	row.insert()


def _batch_t() -> None:
	"""A contract waiting for the returning customer's signature (signature pad, batch T)."""
	from frappe_rental.services.contracts import contracts
	from frappe_rental.services.core import checkout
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
	from frappe_rental.services.contracts import contracts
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


def _batch_x() -> None:
	"""Timesheets (F251 to F258): a provider booking with billed hours and an allowance, one entry waiting
	for approval and one never billed, so the time entry tabs, the Today board alert and the portal have rows."""
	from frappe_rental.services.contracts import contracts, time_entry, timesheets
	from frappe_rental.services.machines import provider
	from frappe_rental.tests.test_contracts import make_contract

	if frappe.db.exists("Rental Unit", {"unit_name": "E2E Photographer"}):
		return
	company = frappe.db.get_single_value("Rental Settings", "default_company") or ensure_setup_complete()
	currency = frappe.db.get_value("Company", company, "default_currency")
	frappe.get_doc(
		{
			"doctype": "Rental Rate Card",
			"card_name": "E2E Hourly",
			"currency": currency,
			"rates": [{"time_unit": "Hour", "rate": 60}],
		}
	).insert()
	frappe.get_doc(
		{
			"doctype": "Rental Type",
			"type_name": "E2E Shoot",
			"mode": "Resource",
			"time_unit": "Hour",
			"requires_hold": 0,
		}
	).insert()
	item = frappe.get_doc(
		{
			"doctype": "Rental Item",
			"item_name": "E2E Photo shoot",
			"rental_type": "E2E Shoot",
			"rate_card": "E2E Hourly",
		}
	).insert()
	unit = frappe.get_doc(
		{
			"doctype": "Rental Unit",
			"unit_name": "E2E Photographer",
			"rental_item": item.name,
			"unit_type": "Provider",
		}
	).insert()
	customer = frappe.db.get_value("Customer", {"customer_name": "Robin Returning"}) or CUSTOMER
	settings = frappe.get_single("Rental Settings")
	settings.set("timesheet_rates", [{"provider": unit.name, "hourly_rate": 70, "overtime_after_hours": 8}])
	settings.save()
	contract = make_contract(
		customer=customer,
		start_date="2020-01-01",  # oldest, so other specs that open the first listed contract still get theirs
		end_date="2028-12-31",
		allocations=[{"allocation_type": "Provider time", "capacity": 4, "exclusive": 0}],
	)
	contracts.send_for_signature(contract)
	contracts.activate(contract, "Jane")
	contract.reload()
	booking = frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"customer": customer,
			"rental_type": "E2E Shoot",
			"company": company,
			"from_datetime": "2028-06-05 09:00:00",
			"to_datetime": "2028-06-05 13:00:00",
			"rental_contract": contract.name,
			"contract_allocation": contract.allocations[0].name,
			"lines": [{"rental_item": item.name, "rental_unit": unit.name, "qty": 1}],
		}
	).insert()
	booking.submit()
	time_entry.log(booking.name, hours=3, day="2028-06-05", note="Portraits")
	time_entry.log(booking.name, hours=2, day="2028-06-06", note="Editing and delivery")
	project = provider.ensure_project(booking)
	row = {"project": project, "hours": 1.5, "is_billable": 1, "billing_hours": 1.5, "billing_rate": 70}
	frappe.get_doc(
		{
			"doctype": "Timesheet",
			"company": company,
			"note": "Second location",
			"rental_approval": "Pending",
			"time_logs": [{**row, "from_time": "2028-06-07 09:00:00"}],
		}
	).insert()
	old = frappe.utils.add_days(frappe.utils.nowdate(), -10)
	stale = frappe.get_doc(
		{"doctype": "Timesheet", "company": company, "time_logs": [{**row, "from_time": f"{old} 09:00:00"}]}
	).insert()
	stale.submit()
	frappe.db.delete("Rental Billable Event", {"source_name": stale.name})
	frappe.db.set_value("Timesheet", stale.name, "rental_billed", 0)
	assert timesheets.unbilled()


def _batch_y() -> None:
	"""Contracts and booking money (batch Y): a confirmed stay with a spare unit and a pricier item (Changes tab),
	a signed contract with a verification code (public check page), a low spare part (Spare parts page) and a staff
	Employee (Staff load page)."""
	from unittest import mock

	from frappe_rental.services.contracts import contracts, esign
	from frappe_rental.tests.test_contracts import make_contract
	from frappe_rental.tests.test_esign import tiny_pdf

	if frappe.db.exists("Rental Type", "E2E Stay"):
		return
	company = frappe.db.get_single_value("Rental Settings", "default_company") or ensure_setup_complete()
	currency = frappe.db.get_value("Company", company, "default_currency")
	for name, rate in (("E2E Stay Card", 100), ("E2E Stay Premium Card", 180)):
		frappe.get_doc(
			{
				"doctype": "Rental Rate Card",
				"card_name": name,
				"currency": currency,
				"rates": [{"time_unit": "Day", "rate": rate}],
			}
		).insert()
	frappe.get_doc(
		{
			"doctype": "Rental Type",
			"type_name": "E2E Stay",
			"mode": "Resource",
			"time_unit": "Day",
			"requires_hold": 0,
		}
	).insert()
	items = {}
	for title, card in (("E2E Suite", "E2E Stay Card"), ("E2E Penthouse", "E2E Stay Premium Card")):
		item = frappe.get_doc(
			{"doctype": "Rental Item", "item_name": title, "rental_type": "E2E Stay", "rate_card": card}
		).insert()
		items[title] = item.name
		for n in range(1, 3):
			frappe.get_doc(
				{"doctype": "Rental Unit", "unit_name": f"{title} {n}", "rental_item": item.name}
			).insert()
	unit = frappe.db.get_value("Rental Unit", {"unit_name": "E2E Suite 1"})
	frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"customer": CUSTOMER,
			"rental_type": "E2E Stay",
			"company": company,
			"from_datetime": "2028-05-10 14:00:00",
			"to_datetime": "2028-05-14 11:00:00",
			"lines": [{"rental_item": items["E2E Suite"], "rental_unit": unit, "qty": 1}],
		}
	).insert().submit()
	contract = make_contract(customer=CUSTOMER, start_date="2020-02-01", end_date="2028-12-31")
	contracts.send_for_signature(contract)
	esign.customer_sign(contract, "Verify Jane", "Verify Jane")
	with mock.patch("frappe.utils.pdf.get_pdf", return_value=tiny_pdf()):
		esign.countersign(contract)
	frappe.db.set_value("Rental Contract", contract.name, "verify_code", "e2e-verify-code")
	part = frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": "E2E Brake pad",
			"item_name": "E2E Brake pad",
			"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"rental_spare_part": 1,
			"reorder_levels": [
				{
					"warehouse": frappe.db.get_value("Warehouse", {"company": company, "is_group": 0}),
					"warehouse_reorder_level": 5,
					"warehouse_reorder_qty": 10,
					"material_request_type": "Purchase",
				}
			],
		}
	).insert()
	entry = frappe.new_doc("Stock Entry")
	entry.update({"stock_entry_type": "Material Receipt", "purpose": "Material Receipt", "company": company})
	entry.append(
		"items",
		{"item_code": part.name, "qty": 2, "t_warehouse": part.reorder_levels[0].warehouse, "basic_rate": 20},
	)
	entry.insert()
	entry.submit()
	if not frappe.db.exists("Gender", "Female"):
		frappe.get_doc({"doctype": "Gender", "gender": "Female"}).insert()
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": "e2e-desk@example.com",
			"first_name": "Desk",
			"send_welcome_email": 0,
			"roles": [{"role": "Rental Agent"}],
		}
	).insert()
	frappe.get_doc(
		{
			"doctype": "Employee",
			"first_name": "Dina Desk",
			"gender": "Female",
			"date_of_birth": "1992-03-04",
			"date_of_joining": "2022-01-01",
			"company": company,
			"user_id": user.name,
			"status": "Active",
		}
	).insert()


def _batch_aa() -> None:
	"""Batch AA: two old closed bookings for the Archive page (one already archived), a key and a webhook."""
	from frappe.utils import add_days, nowdate

	from frappe_rental.services.core import booking_archive

	if frappe.db.exists("Rental Booking Archive", {"customer": CUSTOMER}):
		return
	item = frappe.db.get_value("Rental Item", {"item_name": KIT})
	made = []
	for n in range(2):
		doc = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": CUSTOMER,
				"rental_type": KIT_TYPE,
				"from_datetime": f"2199-0{n + 1}-10 10:00:00",
				"to_datetime": f"2199-0{n + 1}-12 10:00:00",
				"lines": [{"rental_item": item}],
			}
		).insert()
		old = add_days(nowdate(), -900 - n)
		frappe.db.set_value(
			"Rental Booking",
			doc.name,
			{"status": "Closed", "from_datetime": f"{old} 10:00:00", "to_datetime": f"{old} 14:00:00"},
		)
		made.append(doc.name)
	from frappe_rental.services.core import availability

	for name in made:
		availability.release("Rental Booking", name)
	booking_archive.archive_booking(made[0])


def _meters() -> None:
	"""Meters (F269 to F274): a contract with a monthly allowance, one meter over its limit and a reading to review."""
	from frappe.utils import add_days, now_datetime

	from frappe_rental.services.contracts import contracts
	from frappe_rental.services.core import lifecycle
	from frappe_rental.services.machines import metering
	from frappe_rental.tests.test_contracts import make_contract

	customer = frappe.db.get_value("Customer", {"customer_name": "Robin Returning"}) or CUSTOMER
	if frappe.db.exists("Rental Contract", {"customer": customer, "allowance_period": "Monthly"}):
		return
	doc = make_contract(
		customer=customer,
		start_date="2025-06-01",  # sorts between the other two on the portal list
		end_date="2099-12-31",
		included_allowance=100,
		allowance_unit="Hours",
		overage_rate=2,
		allowance_period="Monthly",
		reading_frequency="Weekly",
		overage_tiers=[{"from_qty": 0, "rate": 2}, {"from_qty": 50, "rate": 3}],
	)
	contracts.send_for_signature(doc)
	contracts.activate(doc, "Jane")
	item = frappe.db.get_value("Rental Item", {"item_name": KIT})
	unit = frappe.db.get_value("Rental Unit", {"unit_name": "E2E KIT-09"})
	booking = frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"customer": customer,
			"rental_type": KIT_TYPE,
			"rental_contract": doc.name,
			"from_datetime": "2027-01-10 10:00:00",
			"to_datetime": "2027-01-12 10:00:00",
			"lines": [{"rental_item": item, "rental_unit": unit}],
		}
	).insert()
	lifecycle.place_hold(booking)
	booking.submit()
	metering.create_meter(unit, "Hours", "h", 0, 0, 0, "E2E press hours")
	now = now_datetime()
	metering.record(booking.name, unit, 1000, "API", add_days(now, -1))
	metering.record(booking.name, unit, 1130, "API", now)
	metering.record(booking.name, unit, 900, "API", now)  # lower than the last one: waits for review


def _guarding() -> None:
	"""Security guarding (F275 to F283): three guards (one with an expired medical), a post with a roster for today,
	and an incident shared with the customer of the metered contract."""
	from frappe.utils import add_days, nowdate

	from frappe_rental.services.guarding import guarding

	if frappe.db.exists("Rental Post", {"post_name": "E2E Tower"}):
		return
	customer = frappe.db.get_value("Customer", {"customer_name": "Robin Returning"}) or CUSTOMER
	contract = frappe.db.get_value("Rental Contract", {"customer": customer, "allowance_period": "Monthly"})
	far = add_days(nowdate(), 365)
	for name, medical in (
		("E2E Guard Amal", far),
		("E2E Guard Basem", far),
		("E2E Guard Cairo", add_days(nowdate(), -3)),
	):
		frappe.get_doc(
			{
				"doctype": "Rental Guard",
				"guard_name": name,
				"licence_no": "LIC-" + name[-4:],
				"licence_expiry": far,
				"training_expiry": far,
				"medical_expiry": medical,
			}
		).insert()
	post = frappe.get_doc(
		{
			"doctype": "Rental Post",
			"post_name": "E2E Tower",
			"customer": customer,
			"contract": contract,
			"day_headcount": 2,
			"night_headcount": 1,
			"instructions": "Main gate and car park. Log every visitor.",
		}
	).insert()
	guarding.generate(post.name, nowdate(), 1)
	guarding.issue_equipment(
		frappe.db.get_value("Rental Guard", {"guard_name": "E2E Guard Amal"}), "Radio", 1, "R-1"
	)
	incident = guarding.report_incident(post.name, "Car park barrier forced open at night", "High")
	guarding.share_with_client(incident)


def _cleaning() -> None:
	"""Guard billing (F280, F281) and cleaning (F285 to F290): a rated post with a worked shift last month, a crew, a
	site with a visit today, a finished and scored visit, and a missed one, on the metered contract."""
	from frappe.utils import add_days, add_months, get_first_day, nowdate

	from frappe_rental.services.cleaning import cleaning
	from frappe_rental.services.guarding import guarding

	if frappe.db.exists("Rental Cleaning Site", {"site_name": "E2E Office Block"}):
		return
	customer = frappe.db.get_value("Customer", {"customer_name": "Robin Returning"}) or CUSTOMER
	contract = frappe.db.get_value("Rental Contract", {"customer": customer, "allowance_period": "Monthly"})
	post = frappe.db.get_value("Rental Post", {"post_name": "E2E Tower"})
	if post:
		frappe.db.set_value(
			"Rental Post",
			post,
			{
				"rate": 500,
				"night_premium_percent": 25,
				"overtime_premium_percent": 50,
				"shortfall_credit_percent": 100,
			},
		)
		last = get_first_day(add_months(nowdate(), -1))
		guard = frappe.db.get_value("Rental Guard", {"guard_name": "E2E Guard Amal"})
		name = guarding.add_shift(post, add_days(last, 3), "Day", guard)
		frappe.db.set_value("Rental Shift", name, "status", "Done")
	crew = frappe.get_doc(
		{
			"doctype": "Rental Cleaning Crew",
			"crew_name": "E2E Crew One",
			"supervisor": "Sami",
			"members": [{"member_name": "Ali"}, {"member_name": "Huda"}],
		}
	).insert()
	site = frappe.get_doc(
		{
			"doctype": "Rental Cleaning Site",
			"site_name": "E2E Office Block",
			"customer": customer,
			"contract": contract,
			"crew": crew.name,
			"area_sqm": 320,
			"frequency": "Daily",
			"checklist": "Lobby and stairs\nWindows\nBathrooms",
			"billing_basis": "Per square metre",
			"rate": 4,
			"extra_visit_rate": 150,
			"deep_clean_rate": 600,
		}
	).insert()
	today = nowdate()
	cleaning.add_visit(site.name, today)
	done = cleaning.add_visit(site.name, add_days(today, -3))
	cleaning.complete(
		done, 3, None, ["Lobby and stairs"], [{"item_name": "Soap", "quantity": 4, "unit_cost": 5}]
	)
	cleaning.score(done, 4, "Good work")
	bad = cleaning.add_visit(site.name, add_days(today, -2))
	cleaning.complete(bad, 2)
	cleaning.score(bad, 2, "Bathrooms missed")
	missed = cleaning.add_visit(site.name, add_days(today, -1))
	frappe.db.set_value("Rental Cleaning Visit", missed, "status", "Missed")
