"""Script Report that runs a saved report-builder definition (F123). Auto Email Report (A010) schedules it."""

from frappe import _

from frappe_rental.services.operations import report_builder, scheduled_reports


def execute(filters=None):
	spec = scheduled_reports.parse_definition((filters or {}).get("definition"))
	with scheduled_reports.as_user((filters or {}).get(scheduled_reports.USER_KEY)):
		result = report_builder.run(**spec)
	columns = [
		{"fieldname": c, "label": _(c.replace("_", " ").title()), "fieldtype": "Data", "width": 140}
		for c in result["columns"]
	]
	rows = [{c: report_builder._safe(r.get(c)) for c in result["columns"]} for r in result["rows"]]
	return columns, rows
