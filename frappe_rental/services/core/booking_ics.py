"""Calendar invite (ICS) for a booking (F119), so a customer can add the rental to their own calendar.

Times are written in UTC (Frappe stores datetimes in UTC per the project rules, and this app treats the stored
value as the instant). The UID is stable per booking, so a re-sent invite updates the same entry.
"""

from datetime import timedelta

from frappe.utils import get_datetime, now_datetime

PRODID = "-//Frappe Rental//EN"


def _stamp(value) -> str:
	return get_datetime(value).strftime("%Y%m%dT%H%M%SZ")


def _escape(text: str) -> str:
	return str(text or "").replace("\\", "\\\\").replace(";", r"\;").replace(",", "\\,").replace("\n", "\\n")


def booking_ics(doc, summary: str | None = None) -> str:
	start = get_datetime(doc.from_datetime)
	end = get_datetime(doc.to_datetime) if doc.to_datetime else start + timedelta(hours=1)
	lines = [
		"BEGIN:VCALENDAR",
		"VERSION:2.0",
		f"PRODID:{PRODID}",
		"METHOD:PUBLISH",
		"BEGIN:VEVENT",
		f"UID:{doc.name}@frappe-rental",
		f"DTSTAMP:{_stamp(now_datetime())}",
		f"DTSTART:{_stamp(start)}",
		f"DTEND:{_stamp(end)}",
		f"SUMMARY:{_escape(summary or doc.name)}",
		"END:VEVENT",
		"END:VCALENDAR",
	]
	return "\r\n".join(lines) + "\r\n"
