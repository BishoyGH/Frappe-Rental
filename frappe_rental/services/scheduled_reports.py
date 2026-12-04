"""Scheduled report emails (F132).

A Rental Scheduled Report keeps a report-builder definition (F123), a frequency, a format (CSV or PDF) and a list of
recipients. The daily job sends every enabled report that is due. The report runs with the permissions of the user who
owns the schedule, so a recipient can never see more than its owner could. One failing report records its error and
does not stop the others. Sending twice on the same day is prevented by ``last_sent_on``.
"""

import csv
import io
import json

import frappe
from frappe import _
from frappe.utils import escape_html, get_datetime, getdate, now_datetime, validate_email_address

from frappe_rental.services import report_builder

DOCTYPE = "Rental Scheduled Report"
MAX_RECIPIENTS = 20
MIN_DAYS = {"Daily": 1, "Weekly": 7}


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


def validate(doc) -> None:
	parse_recipients(doc.recipients)
	parse_definition(doc.definition)


def is_due(doc, today=None) -> bool:
	today = getdate(today or now_datetime())
	if not doc.enabled:
		return False
	if not doc.last_sent_on:
		return True
	last = getdate(get_datetime(doc.last_sent_on))
	if doc.frequency == "Monthly":
		return (today.year, today.month) > (last.year, last.month)
	return (today - last).days >= MIN_DAYS.get(doc.frequency, 7)


def _pdf(result: dict, title: str) -> bytes:
	from frappe.utils.pdf import get_pdf

	head = "".join(f"<th>{escape_html(c)}</th>" for c in result["columns"])
	rows = "".join(
		"<tr>"
		+ "".join(
			f"<td>{escape_html(str(r.get(c) if r.get(c) is not None else ''))}</td>"
			for c in result["columns"]
		)
		+ "</tr>"
		for r in result["rows"]
	)
	html = (
		f"<h3>{escape_html(title)}</h3><table border='1' cellspacing='0' cellpadding='3'>"
		f"<tr>{head}</tr>{rows}</table>"
	)
	return get_pdf(html)


def build(doc) -> tuple[str, bytes | str, int]:
	"""(file name, content, row count) of the report in the schedule's format."""
	spec = parse_definition(doc.definition)
	result = report_builder.run(**spec)
	stem = frappe.scrub(doc.title) or "report"
	if doc.report_format == "PDF":
		return f"{stem}.pdf", _pdf(result, doc.title), len(result["rows"])
	buf = io.StringIO()
	writer = csv.writer(buf)
	writer.writerow(result["columns"])
	for row in result["rows"]:
		writer.writerow([report_builder._safe(row.get(c)) for c in result["columns"]])
	return f"{stem}.csv", buf.getvalue(), len(result["rows"])


def send(name: str) -> dict:
	"""Run one schedule now as its owner and email the file. Records the outcome on the schedule."""
	doc = frappe.get_doc(DOCTYPE, name)
	recipients = parse_recipients(doc.recipients)
	previous = frappe.session.user
	frappe.set_user(doc.owner)
	try:
		fname, content, count = build(doc)
	finally:
		frappe.set_user(previous)
	frappe.sendmail(
		recipients=recipients,
		subject=_("Report: {0}").format(doc.title),
		message=_("The report {0} is attached ({1} rows).").format(escape_html(doc.title), count),
		attachments=[{"fname": fname, "fcontent": content}],
		now=False,
	)
	frappe.db.set_value(DOCTYPE, name, {"last_sent_on": now_datetime(), "last_error": ""})
	return {"name": name, "rows": count, "recipients": recipients, "file": fname}


def run_due() -> list[str]:
	"""Daily job: send every enabled schedule that is due."""
	sent = []
	for name in frappe.get_all(DOCTYPE, filters={"enabled": 1}, pluck="name"):
		doc = frappe.get_doc(DOCTYPE, name)
		if not is_due(doc):
			continue
		frappe.db.savepoint("rental_scheduled_report")
		try:
			send(name)
			sent.append(name)
		except Exception as e:
			frappe.db.rollback(save_point="rental_scheduled_report")
			frappe.clear_messages()
			frappe.db.set_value(
				DOCTYPE, name, "last_error", (frappe.utils.strip_html(str(e)) or type(e).__name__)[:140]
			)
	return sent
