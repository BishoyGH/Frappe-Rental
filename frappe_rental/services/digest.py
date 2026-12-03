"""Daily digest email to managers (F112): today's arrivals, departures and overdue returns.

Opt in with Rental Settings > "Email a daily digest to managers". The digest goes to every enabled system user
with the Rental Manager role. An empty day sends nothing.
"""

import frappe
from frappe import _
from frappe.utils import get_datetime, getdate, now_datetime

STATUS_ARRIVING = "Confirmed"
STATUS_OUT = "Checked Out"


def _day(as_of):
	day = getdate(as_of or now_datetime())
	return f"{day} 00:00:00", f"{day} 23:59:59"


def build(as_of=None) -> dict:
	start, end = _day(as_of)
	fields = ["name", "customer", "from_datetime", "to_datetime"]
	arrivals = frappe.get_all(
		"Rental Booking",
		filters={"status": STATUS_ARRIVING, "from_datetime": ["between", [start, end]]},
		fields=fields,
		order_by="from_datetime",
	)
	departures = frappe.get_all(
		"Rental Booking",
		filters={"status": STATUS_OUT, "to_datetime": ["between", [start, end]]},
		fields=fields,
		order_by="to_datetime",
	)
	overdue = frappe.get_all(
		"Rental Booking",
		filters={"status": STATUS_OUT, "to_datetime": ["<", get_datetime(start)]},
		fields=fields,
		order_by="to_datetime",
	)
	return {"arrivals": arrivals, "departures": departures, "overdue": overdue}


def render(data: dict) -> str:
	sections = (
		(_("Arrivals today"), data["arrivals"]),
		(_("Departures today"), data["departures"]),
		(_("Overdue returns"), data["overdue"]),
	)
	parts = []
	for title, rows in sections:
		if not rows:
			continue
		items = "".join(
			f"<li>{frappe.utils.escape_html(r['name'])} {frappe.utils.escape_html(r['customer'] or '')}</li>"
			for r in rows
		)
		parts.append(f"<h4>{frappe.utils.escape_html(title)} ({len(rows)})</h4><ul>{items}</ul>")
	return "".join(parts)


def send_daily(as_of=None) -> int:
	"""Daily job. Returns the number of recipients mailed."""
	if not frappe.db.get_single_value("Rental Settings", "daily_digest"):
		return 0
	body = render(build(as_of))
	if not body:
		return 0
	from frappe_rental.services import staff_alerts

	recipients = staff_alerts.users_with_role("Rental Manager")
	if recipients:
		frappe.sendmail(recipients=recipients, subject=_("Rental: daily digest"), message=body, now=False)
	return len(recipients)
