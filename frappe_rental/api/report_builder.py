"""Report builder endpoints (F123). Reads follow the caller's document permissions."""

import json

import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.operations import report_builder


def _json(value, label: str):
	if isinstance(value, str):
		try:
			return json.loads(value) if value else None
		except ValueError:
			frappe.throw(_("{0} is not valid JSON").format(label))
	return value


@frappe.whitelist(methods=["GET", "POST"])
def sources() -> list[dict]:
	require_staff()
	return report_builder.sources()


@frappe.whitelist(methods=["GET", "POST"])
def run(
	doctype: str,
	columns: str | list | None = None,
	filters: str | list | None = None,
	group_by: str | None = None,
	period: str | None = None,
	measures: str | list | None = None,
	order_by: str | None = None,
) -> dict:
	require_staff()
	return report_builder.run(
		doctype,
		_json(columns, _("Columns")),
		_json(filters, _("Filters")),
		group_by,
		period,
		_json(measures, _("Measures")),
		order_by,
	)


@frappe.whitelist(methods=["GET", "POST"])
def export(
	doctype: str,
	columns: str | list | None = None,
	filters: str | list | None = None,
	group_by: str | None = None,
	period: str | None = None,
	measures: str | list | None = None,
	order_by: str | None = None,
) -> str:
	"""The same report as CSV text."""
	require_staff()
	return report_builder.export_csv(
		doctype=doctype,
		columns=_json(columns, _("Columns")),
		filters=_json(filters, _("Filters")),
		group_by=group_by,
		period=period,
		measures=_json(measures, _("Measures")),
		order_by=order_by,
	)
