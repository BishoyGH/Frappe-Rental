"""Guest messages around a stay: pre-arrival (F116) and review request (F115), both from a daily job.

Each fires its event once per booking through ``events.emit``, so running the job twice, or several days in a
row, never sends a second message. Email and staff rules attach to the events like any other.
"""

import frappe
from frappe.utils import add_days, add_to_date, get_datetime, getdate, now_datetime

REVIEW_DELAY_DAYS = 1
REVIEW_WINDOW_DAYS = 30


def pre_arrival(as_of=None) -> int:
	"""Fire ``pre_arrival`` for every confirmed booking that starts tomorrow."""
	from frappe_rental.services.operations import events

	tomorrow = add_days(getdate(as_of or now_datetime()), 1)
	names = frappe.get_all(
		"Rental Booking",
		filters={
			"status": "Confirmed",
			"from_datetime": ["between", [f"{tomorrow} 00:00:00", f"{tomorrow} 23:59:59"]],
		},
		pluck="name",
	)
	return sum(1 for n in names if events.emit("pre_arrival", frappe.get_doc("Rental Booking", n)))


def review_requests(as_of=None) -> int:
	"""Fire ``review_requested`` once for bookings returned at least a day ago, for the last 30 days."""
	from frappe_rental.services.operations import events

	now = get_datetime(as_of or now_datetime())
	logs = frappe.get_all(
		"Rental Event Log",
		filters={
			"event": "returned",
			"reference_doctype": "Rental Booking",
			"creation": [
				"between",
				[add_to_date(now, days=-REVIEW_WINDOW_DAYS), add_to_date(now, days=-REVIEW_DELAY_DAYS)],
			],
		},
		pluck="reference_name",
	)
	fired = 0
	for name in set(logs):
		if frappe.db.exists("Rental Booking", name) and events.emit(
			"review_requested", frappe.get_doc("Rental Booking", name)
		):
			fired += 1
	return fired


def run() -> None:
	pre_arrival()
	review_requests()
