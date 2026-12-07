"""Scheduled report emails (F132, replaced by native Auto Email Report in A010).

A schedule is an ordinary Auto Email Report on the Script Report "Rental Builder Report". Its report filter holds the
report-builder definition (F123), so Frappe's own scheduler, formats (HTML, CSV, XLSX, PDF), "send only if data" and
email queue do the sending. What stays here: input checks, the owner rule (a report runs with the rights of the user
who owns the schedule, so a recipient never sees more than its owner could) and the list shape the page uses.
"""

import json
from contextlib import contextmanager

import frappe
from frappe import _
from frappe.utils import validate_email_address

from frappe_rental.services import report_builder

DOCTYPE = "Auto Email Report"
REPORT = "Rental Builder Report"
USER_KEY = "_user"
MAX_RECIPIENTS = 20
FORMATS = ("CSV", "PDF", "HTML", "XLSX")
FREQUENCIES = ("Daily", "Weekly", "Monthly")


def parse_recipients(text: str) -> list[str]:
	out = []
	for raw in (text or "").replace(";", ",").replace("\n", ",").split(","):
		addr = raw.strip()
		if not addr:
			continue
		if not validate_email_address(addr):
			frappe.throw(_("{0} is not a valid email address").format(addr))
		if addr.lower() not in (a.lower() for a in out):
			out.append(addr)
	if not out:
		frappe.throw(_("Add at least one recipient"))
	if len(out) > MAX_RECIPIENTS:
		frappe.throw(_("At most {0} recipients").format(MAX_RECIPIENTS))
	return out


def parse_definition(text) -> dict:
	try:
		spec = json.loads(text) if isinstance(text, str) else dict(text or {})
	except ValueError:
		frappe.throw(_("The report definition is not valid JSON"))
	if not isinstance(spec, dict) or not spec.get("doctype"):
		frappe.throw(_("The report definition needs a doctype"))
	allowed = {"doctype", "columns", "filters", "group_by", "period", "measures", "order_by"}
	extra = set(spec) - allowed
	if extra:
		frappe.throw(_("Unknown report settings: {0}").format(", ".join(sorted(extra))))
	return spec


@contextmanager
def as_user(user: str | None):
	"""Run the report as the schedule's owner. Frappe's job runs as Administrator, which would see everything."""
	previous = frappe.session.user
	if user and user != previous:
		frappe.set_user(user)
	try:
		yield
	finally:
		if frappe.session.user != previous:
			frappe.set_user(previous)


def _filters(doc) -> dict:
	try:
		return json.loads(doc.filters) if isinstance(doc.filters, str) else dict(doc.filters or {})
	except ValueError:
		return {}


def validate(doc, method=None) -> None:
	"""doc_events hook of Auto Email Report: only our report is checked."""
	if doc.report != REPORT:
		return
	filters = _filters(doc)
	parse_definition(filters.get("definition"))
	if doc.user != frappe.session.user and "System Manager" not in frappe.get_roles():
		frappe.throw(_("A report schedule can only run as yourself"), frappe.PermissionError)
	filters[USER_KEY] = doc.user
	doc.filters = json.dumps(filters)


def create(title: str, definition, recipients: str, frequency: str, report_format: str, enabled: int = 1):
	if frequency not in FREQUENCIES:
		frappe.throw(_("Frequency must be Daily, Weekly or Monthly"))
	if report_format not in FORMATS:
		frappe.throw(_("Unknown report format"))
	spec = parse_definition(definition)
	emails = parse_recipients(recipients)
	if not (title or "").strip():
		frappe.throw(_("Add a title"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"report": REPORT,
			"user": frappe.session.user,
			"description": title.strip(),
			"email_to": "\n".join(emails),
			"frequency": frequency,
			"format": report_format,
			"enabled": 1 if int(enabled) else 0,
			"filters": json.dumps({"definition": json.dumps(spec)}),
		}
	)
	doc.insert()
	return doc


def rows() -> list[dict]:
	out = []
	for r in frappe.get_list(
		DOCTYPE,
		filters={"report": REPORT},
		fields=["name", "description", "enabled", "frequency", "format", "email_to", "filters"],
		order_by="description asc",
	):
		out.append(
			{
				"name": r.name,
				"title": r.description,
				"enabled": r.enabled,
				"frequency": r.frequency,
				"report_format": r.format,
				"recipients": ", ".join((r.email_to or "").split()),
				"definition": _filters(r).get("definition") or "",
				"last_sent_on": last_sent(r.name),
				"last_error": "",
			}
		)
	return out


def last_sent(name: str):
	return frappe.db.get_value(
		"Email Queue",
		{"reference_doctype": DOCTYPE, "reference_name": name},
		"creation",
		order_by="creation desc",
	)


def send(name: str) -> dict:
	"""Send one schedule now through the native Auto Email Report."""
	doc = frappe.get_doc(DOCTYPE, name)
	doc.check_permission("write")
	if doc.report != REPORT:
		frappe.throw(_("Not a rental report schedule"))
	doc.send()
	return {"name": name, "recipients": doc.email_to.split(), "file": doc.get_file_name()}
