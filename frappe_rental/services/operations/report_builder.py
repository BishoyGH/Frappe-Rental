"""Report builder (F123): pick columns, filters and a grouping over a fixed set of rental documents.

Only the fields listed in ``SOURCES`` can be chosen, so a request can never reach other data. Rows are read with
``frappe.get_list`` (the caller's permissions apply) and grouped in Python, which behaves the same on Frappe
v15 and v16. Results are capped at ``MAX_ROWS``; the response says when the cap was hit.
"""

import csv
import io
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt

MAX_ROWS = 5000
OPS = {"=", "!=", ">", ">=", "<", "<=", "like", "in", "not in"}
SOURCES = {
	"Rental Booking": {
		"columns": (
			"name",
			"customer",
			"rental_type",
			"location",
			"status",
			"from_datetime",
			"to_datetime",
			"source",
			"currency",
			"net_total",
			"grand_total",
			"deposit_paid",
			"balance",
		),
		"group_by": ("customer", "rental_type", "location", "status", "source", "from_datetime"),
		"measures": ("net_total", "grand_total", "deposit_paid", "balance"),
	},
	"Rental Contract": {
		"columns": (
			"name",
			"customer",
			"rental_type",
			"status",
			"start_date",
			"end_date",
			"currency",
			"auto_renew",
		),
		"group_by": ("customer", "rental_type", "status", "start_date"),
		"measures": ("early_termination_fee", "damage_liability_cap"),
	},
	"Rental Damage Report": {
		"columns": (
			"name",
			"rental_booking",
			"rental_unit",
			"customer",
			"reported_on",
			"status",
			"settlement",
			"estimate_amount",
			"approved_amount",
		),
		"group_by": ("customer", "status", "settlement", "reported_on"),
		"measures": ("estimate_amount", "approved_amount"),
	},
	"Rental Unit": {
		"columns": ("name", "unit_name", "rental_item", "rental_type", "status", "location"),
		"group_by": ("rental_item", "rental_type", "status", "location"),
		"measures": (),
	},
}


def sources() -> list[dict]:
	"""What the UI may offer: source documents with their columns, groupings and measures."""
	return [
		{
			"doctype": dt,
			"columns": list(s["columns"]),
			"group_by": list(s["group_by"]),
			"measures": list(s["measures"]),
		}
		for dt, s in SOURCES.items()
		if frappe.has_permission(dt, "read")
	]


def _source(doctype: str) -> dict:
	if doctype not in SOURCES:
		frappe.throw(_("{0} is not available in the report builder").format(doctype))
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return SOURCES[doctype]


def _pick(values, allowed, label: str) -> list[str]:
	values = list(values or [])
	for v in values:
		if v not in allowed:
			frappe.throw(_("{0} {1} is not allowed").format(label, v))
	return values


def _filters(spec: dict, filters) -> list:
	allowed = set(spec["columns"]) | set(spec["group_by"]) | set(spec["measures"])
	out = []
	for f in filters or []:
		field, op = f.get("field"), (f.get("op") or "=").lower()
		if field not in allowed:
			frappe.throw(_("Filter field {0} is not allowed").format(field))
		if op not in OPS:
			frappe.throw(_("Filter operator {0} is not allowed").format(op))
		value = f.get("value")
		if op in ("in", "not in"):
			value = [v.strip() for v in value.split(",")] if isinstance(value, str) else list(value or [])
		out.append([field, op, value])
	return out


def _bucket(value, period: str | None):
	if value in (None, ""):
		return ""
	text = str(value)
	return text[:7] if period == "month" else text[:10] if period == "day" else text


def run(
	doctype: str,
	columns=None,
	filters=None,
	group_by: str | None = None,
	period: str | None = None,
	measures=None,
	order_by: str | None = None,
) -> dict:
	"""Run a report. Without ``group_by`` returns rows of ``columns``; with it, one row per group with a count and sums."""
	spec = _source(doctype)
	filters_list = _filters(spec, filters)
	if period not in (None, "", "day", "month"):
		frappe.throw(_("Period must be day or month"))
	if group_by:
		_pick([group_by], spec["group_by"], _("Group by"))
		measures = _pick(measures or [], spec["measures"], _("Measure"))
		fields = list({group_by, *measures})
	else:
		columns = _pick(columns or spec["columns"][:6], spec["columns"], _("Column"))
		fields = columns
	rows = frappe.get_list(
		doctype, fields=fields, filters=filters_list, limit=MAX_ROWS + 1, order_by="creation desc"
	)
	truncated = len(rows) > MAX_ROWS
	rows = rows[:MAX_ROWS]
	if group_by:
		groups = defaultdict(lambda: {"count": 0, **{m: 0.0 for m in measures}})
		for r in rows:
			g = groups[_bucket(r.get(group_by), period)]
			g["count"] += 1
			for m in measures:
				g[m] += flt(r.get(m))
		data = [
			{group_by: k, **{m: flt(v[m], 2) if m != "count" else v[m] for m in v}} for k, v in groups.items()
		]
		sort = order_by if order_by in ("count", *measures) else group_by
		data.sort(key=lambda r: (r[sort] is None, r[sort]), reverse=sort != group_by)
		columns = [group_by, "count", *measures]
	else:
		data = [dict(r) for r in rows]
		if order_by in columns:
			data.sort(key=lambda r: (r.get(order_by) is None, r.get(order_by)))
	return {"doctype": doctype, "columns": columns, "rows": data, "truncated": truncated}


def export_csv(**kwargs) -> str:
	result = run(**kwargs)
	buffer = io.StringIO()
	writer = csv.writer(buffer)
	writer.writerow(result["columns"])
	for row in result["rows"]:
		writer.writerow([_safe(row.get(c)) for c in result["columns"]])
	return buffer.getvalue()


def _safe(value) -> str:
	text = "" if value is None else str(value)
	return "'" + text if text[:1] in ("=", "+", "-", "@") else text
