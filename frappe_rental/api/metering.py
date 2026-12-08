"""Metered usage API (T49, F269 to F274): readings, meters, swap and reset, review, usage per contract."""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.contracts import contract_views
from frappe_rental.services.machines import meter_periods, metering


def _can(doctype: str, ptype: str = "read", name: str | None = None) -> None:
	if not frappe.has_permission(doctype, ptype, name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
def add_reading(
	booking: str,
	unit: str,
	reading: float,
	read_on: str | None = None,
	meter: str | None = None,
	estimated: int = 0,
) -> dict:
	_can("Rental Meter Reading", "create")
	_can("Rental Booking", "read", booking)
	name = metering.record(booking, unit, reading, "API", read_on, meter=meter, estimated=estimated)
	return {
		"name": name,
		"review_status": frappe.db.get_value("Rental Meter Reading", name, "review_status"),
		**metering.summary(booking),
	}


@frappe.whitelist(methods=["GET", "POST"])
def summary(booking: str) -> dict:
	_can("Rental Booking", "read", booking)
	return metering.summary(booking)


@frappe.whitelist(methods=["GET", "POST"])
def meters(unit: str | None = None, status: str | None = None) -> list[dict]:
	_can("Rental Meter")
	filters = {}
	if unit:
		filters["rental_unit"] = unit
	if status:
		filters["status"] = status
	rows = frappe.get_all(
		"Rental Meter",
		filters=filters,
		fields=[
			"name",
			"meter_label",
			"rental_unit",
			"kind",
			"meter_unit",
			"status",
			"start_value",
			"rollover_limit",
			"max_jump",
			"replaced_by",
		],
		order_by="modified desc",
		limit=300,
	)
	for r in rows:
		last = metering.last_reading(r.name)
		r["last_reading"] = last and last.reading
		r["last_on"] = last and last.read_on
		r["estimated"] = bool(last and last.estimated)
		r["booking"] = last and last.rental_booking
	return rows


@frappe.whitelist(methods=["POST"])
def create_meter(
	unit: str,
	kind: str = "Hours",
	meter_unit: str | None = None,
	start_value: float = 0,
	rollover_limit: float = 0,
	max_jump: float = 0,
	label: str | None = None,
) -> str:
	_can("Rental Meter", "create")
	return metering.create_meter(unit, kind, meter_unit, start_value, rollover_limit, max_jump, label)


@frappe.whitelist(methods=["POST"])
def swap(
	meter: str, new_start_value: float = 0, final_reading: float | None = None, booking: str | None = None
) -> str:
	_can("Rental Meter", "write", meter)
	return metering.swap(meter, new_start_value, final_reading, booking)


@frappe.whitelist(methods=["POST"])
def reset(meter: str, booking: str, final_reading: float, new_value: float = 0) -> dict:
	_can("Rental Meter", "write", meter)
	_can("Rental Booking", "read", booking)
	return metering.reset(meter, booking, final_reading, new_value)


@frappe.whitelist(methods=["POST"])
def estimate(meter: str, booking: str) -> str:
	_can("Rental Meter Reading", "create")
	_can("Rental Booking", "read", booking)
	return metering.estimate(meter, booking)


@frappe.whitelist(methods=["GET", "POST"])
def history(meter: str) -> list[dict]:
	_can("Rental Meter", "read", meter)
	return frappe.get_all(
		"Rental Meter Reading",
		filters={"meter": meter},
		fields=[
			"name",
			"reading",
			"read_on",
			"source",
			"estimated",
			"is_reset",
			"rolled_over",
			"review_status",
			"review_reason",
			"photo",
			"rental_booking",
			"rental_timesheet",
			"source_visit",
		],
		order_by="read_on desc, creation desc",
		limit=200,
	)


@frappe.whitelist(methods=["GET", "POST"])
def review_queue() -> list[dict]:
	_can("Rental Meter Reading")
	return metering.review_queue()


@frappe.whitelist(methods=["POST"])
def review(reading: str, approve: int = 1) -> str:
	_can("Rental Meter Reading", "write", reading)
	return metering.review(reading, bool(int(approve)))


@frappe.whitelist(methods=["GET", "POST"])
def usage_overview() -> dict:
	"""Contracts with a period allowance (most used first) and the meters overdue for a reading."""
	_can("Rental Contract")
	return {"contracts": meter_periods.overview(), "overdue": meter_periods.missed_readings()}


@frappe.whitelist(methods=["GET", "POST"])
def contract_usage(contract: str, on: str | None = None) -> dict:
	_can("Rental Contract", "read", contract)
	return meter_periods.report(contract, on)


@frappe.whitelist(methods=["POST"])
def bill_period(contract: str, on: str) -> str | None:
	"""Bill a finished period now instead of waiting for the daily run."""
	_can("Rental Contract", "write", contract)
	return meter_periods.bill_period(contract, on)


@frappe.whitelist(methods=["POST"])
def my_add_reading(
	contract: str,
	meter: str,
	reading: float,
	photo_name: str | None = None,
	photo_data: str | None = None,
) -> dict:
	"""A customer sends a reading for a meter on their contract (portal)."""
	require_signed_in()
	doc = contract_views.customer_contract(contract)
	m = frappe.db.get_value("Rental Meter", meter, ["rental_unit", "status"], as_dict=True)
	booking = m and frappe.db.sql(
		"""select b.name from `tabRental Booking` b join `tabRental Booking Line` l on l.parent=b.name
		where b.rental_contract=%s and b.docstatus=1 and l.rental_unit=%s and b.status in ('Confirmed', 'Checked Out')
		order by b.from_datetime desc limit 1""",
		(doc.name, m.rental_unit),
	)
	if not booking or m.status != "Active":
		frappe.throw(_("Meter not found"), frappe.DoesNotExistError)
	# the customer may not hold desk rights; ownership of the contract and unit was checked above
	name = metering.record_for_customer(booking[0][0], m.rental_unit, reading, meter, photo_name, photo_data)
	return {"name": name, "review_status": frappe.db.get_value("Rental Meter Reading", name, "review_status")}
