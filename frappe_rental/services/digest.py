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


def weekly(as_of=None) -> dict:
	"""What changed in the last 7 days against the 7 before (F250). Counts and revenue; no wording model."""
	from datetime import timedelta

	end = getdate(as_of or now_datetime())
	start = end - timedelta(days=7)
	prev = start - timedelta(days=7)

	def count(doctype, field, a, b, **filters):
		return frappe.db.count(doctype, {field: ["between", [f"{a} 00:00:00", f"{b} 23:59:59"]], **filters})

	def window(a, b):
		return {
			"bookings": count("Rental Booking", "creation", a, b, docstatus=1),
			"cancelled": count("Rental Booking", "modified", a, b, status="Cancelled"),
			"damage_reports": count("Rental Damage Report", "creation", a, b),
			"handovers": count("Rental Handover", "creation", a, b, docstatus=1),
		}

	now, before = window(start, end), window(prev, start - timedelta(days=1))
	return {
		"from": start,
		"to": end,
		"this_week": now,
		"last_week": before,
		"change": {k: now[k] - before[k] for k in now},
	}


def render_weekly(data: dict) -> str:
	lines = []
	for key, label in (
		("bookings", _("Bookings")),
		("cancelled", _("Cancelled")),
		("damage_reports", _("Damage reports")),
		("handovers", _("Handovers")),
	):
		delta = data["change"][key]
		lines.append(
			f"<li>{frappe.utils.escape_html(label)}: {data['this_week'][key]} ({'+' if delta >= 0 else ''}{delta})</li>"
		)
	return f"<ul>{''.join(lines)}</ul>"


def send_weekly(as_of=None) -> int:
	"""Weekly job (Mondays) for managers who opted in to the digest. Returns the recipients mailed."""
	if not frappe.db.get_single_value("Rental Settings", "daily_digest"):
		return 0
	if getdate(as_of or now_datetime()).weekday() != 0:
		return 0
	from frappe_rental.services import staff_alerts

	recipients = staff_alerts.users_with_role("Rental Manager")
	if recipients:
		frappe.sendmail(
			recipients=recipients,
			subject=_("Rental: what changed this week"),
			message=render_weekly(weekly(as_of)),
			now=False,
		)
	return len(recipients)
