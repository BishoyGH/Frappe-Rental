"""Provider payouts and commission statements (F234).

A payout is the money a provider (a Rental Unit of type Provider) earns in a period: the amount of its lines
on submitted, not cancelled bookings that start in the period, less the business's commission
(``commission_percent`` on the unit, or the percentage given). One payout exists per provider and period, so
``create`` can be run twice; a Draft is recalculated, a Paid one is kept as it was.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

DOCTYPE = "Rental Provider Payout"


def _lines(unit, start, end) -> list[dict]:
	rows = frappe.db.sql(
		"""select b.name as booking, b.customer, b.from_datetime, l.amount
		from `tabRental Booking Line` l join `tabRental Booking` b on b.name = l.parent
		where l.rental_unit = %(unit)s and b.docstatus = 1 and b.status != 'Cancelled'
		and date(b.from_datetime) between %(start)s and %(end)s order by b.from_datetime""",
		{"unit": unit, "start": start, "end": end},
		as_dict=True,
	)
	return [
		{
			"booking": r.booking,
			"customer": r.customer,
			"date": str(getdate(r.from_datetime)),
			"amount": flt(r.amount, 2),
		}
		for r in rows
	]


def statement(unit: str, from_date, to_date, commission_percent=None) -> dict:
	if frappe.db.get_value("Rental Unit", unit, "unit_type") != "Provider":
		frappe.throw(_("{0} is not a provider").format(unit))
	start, end = getdate(from_date), getdate(to_date)
	if end < start:
		frappe.throw(_("The period ends before it starts"))
	pct = flt(
		commission_percent
		if commission_percent not in (None, "")
		else frappe.db.get_value("Rental Unit", unit, "commission_percent")
	)
	if not 0 <= pct <= 100:
		frappe.throw(_("Commission must be between 0 and 100 percent"))
	lines = _lines(unit, start, end)
	gross = flt(sum(r["amount"] for r in lines), 2)
	commission = flt(gross * pct / 100, 2)
	return {
		"rental_unit": unit,
		"from_date": str(start),
		"to_date": str(end),
		"commission_percent": pct,
		"gross": gross,
		"commission": commission,
		"net": flt(gross - commission, 2),
		"lines": lines,
	}


def create(unit: str, from_date, to_date, commission_percent=None) -> str:
	import json

	if not frappe.has_permission(DOCTYPE, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	data = statement(unit, from_date, to_date, commission_percent)
	existing = frappe.db.get_value(
		DOCTYPE, {"rental_unit": unit, "from_date": data["from_date"], "to_date": data["to_date"]}
	)
	values = {k: data[k] for k in ("commission_percent", "gross", "commission", "net")}
	values["lines"] = json.dumps(data["lines"])
	if existing:
		doc = frappe.get_doc(DOCTYPE, existing)
		if doc.status == "Paid":
			return doc.name
		doc.update(values)
		doc.save()
		return doc.name
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rental_unit": unit,
			"from_date": data["from_date"],
			"to_date": data["to_date"],
			**values,
		}
	)
	doc.insert()
	return doc.name


def mark_paid(name: str, paid_on=None) -> dict:
	doc = frappe.get_doc(DOCTYPE, name)
	if not frappe.has_permission(DOCTYPE, "write", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if doc.status == "Paid":
		return {"name": name, "status": "Paid"}
	doc.status, doc.paid_on = "Paid", getdate(paid_on or nowdate())
	doc.save()
	return {"name": name, "status": "Paid"}


def self_billing_statement(name: str) -> dict:
	"""F054: the self-billing statement of a payout, ready to print or save as CSV.

	The business issues it on the provider's behalf: the provider's own lines, the commission kept and the net
	owed. ``csv`` is the same data as comma separated text.
	"""
	import csv
	import io
	import json

	doc = frappe.get_doc(DOCTYPE, name)
	if not frappe.has_permission(DOCTYPE, "read", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	lines = json.loads(doc.lines or "[]")
	out = io.StringIO()
	writer = csv.writer(out)
	writer.writerow(["Booking", "Customer", "Date", "Amount"])
	for r in lines:
		writer.writerow([r["booking"], r["customer"], r["date"], f"{flt(r['amount'], 2):.2f}"])
	writer.writerow([])
	writer.writerow(["Gross", "", "", f"{flt(doc.gross, 2):.2f}"])
	writer.writerow([f"Commission {flt(doc.commission_percent)}%", "", "", f"{flt(doc.commission, 2):.2f}"])
	writer.writerow(["Net payable", "", "", f"{flt(doc.net, 2):.2f}"])
	return {
		"name": doc.name,
		"rental_unit": doc.rental_unit,
		"unit_name": frappe.db.get_value("Rental Unit", doc.rental_unit, "unit_name"),
		"from_date": str(doc.from_date),
		"to_date": str(doc.to_date),
		"status": doc.status,
		"paid_on": str(doc.paid_on) if doc.paid_on else None,
		"commission_percent": flt(doc.commission_percent),
		"gross": flt(doc.gross, 2),
		"commission": flt(doc.commission, 2),
		"net": flt(doc.net, 2),
		"lines": lines,
		"csv": out.getvalue(),
	}


def payouts(unit: str | None = None, status: str | None = None) -> list[dict]:
	filters = {}
	if unit:
		filters["rental_unit"] = unit
	if status:
		filters["status"] = status
	return frappe.get_list(
		DOCTYPE,
		filters=filters,
		fields=[
			"name",
			"rental_unit",
			"from_date",
			"to_date",
			"gross",
			"commission",
			"net",
			"status",
			"paid_on",
		],
		order_by="to_date desc, creation desc",
		limit_page_length=200,
	)


def my_statements(user: str) -> list[dict]:
	"""Payouts of the provider units that belong to ``user`` (Employee.user_id)."""
	employees = frappe.get_all("Employee", {"user_id": user}, pluck="name")
	if not employees:
		return []
	units = frappe.get_all(
		"Rental Unit", filters={"unit_type": "Provider", "employee": ["in", employees]}, pluck="name"
	)
	if not units:
		return []
	return frappe.get_all(
		DOCTYPE,
		filters={"rental_unit": ["in", units]},
		fields=[
			"name",
			"rental_unit",
			"from_date",
			"to_date",
			"gross",
			"commission",
			"net",
			"status",
			"paid_on",
		],
		order_by="to_date desc",
		limit_page_length=100,
	)
