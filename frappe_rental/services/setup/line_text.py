"""Line text and item mapping for rent and over-use invoice lines (F300, F301).

Sales Order and invoice lines get their description from a template with placeholders in curly braces, for example
``{unit} ({brand} {model}) {period}``. The template is looked up from the most specific place: the contract, then the
Rental Type, then Rental Settings; with none set, the built-in text of each line is kept, so nothing changes until
someone writes a template. A placeholder with no value on that line is replaced by nothing, and a name the line does
not know is left as typed, so a typing mistake is visible on the invoice and in the preview (``unknown``).

The same lookup order decides the ERPNext Item on the line: ``rent_item`` and ``overage_item`` on the contract, then on
the Rental Type; empty means the Item the rental item or the billable event already uses.
"""

import re

import frappe
from frappe import _
from frappe.utils import flt, fmt_money

KINDS = ("rent", "overage")
_TOKEN = re.compile(r"\{(\w+)\}")


def placeholders(kind: str) -> list[dict]:
	"""The names a template of this kind can use, each with a label and a sample for the live preview."""
	if kind not in KINDS:
		frappe.throw(_("Unknown line kind {0}").format(kind))
	common = [
		("unit", _("Unit or machine"), "KM-0412"),
		("item", _("Rental item"), "Kyocera TASKalfa 3253ci"),
		("brand", _("Brand"), "Kyocera"),
		("model", _("Model"), "TASKalfa 3253ci"),
		("serial", _("Serial number"), "VKK1234567"),
		("print_type", _("Print type"), _("Colour")),
		("contract", _("Contract"), "RC-2026-0007"),
		("customer", _("Customer"), "Delta Trading"),
		("site", _("Site"), "Maadi branch"),
		("period_from", _("Period from"), "2026-07-01"),
		("period_to", _("Period to"), "2026-07-31"),
		("period", _("Period"), _("{0} to {1}").format("2026-07-01", "2026-07-31")),
		("amount", _("Amount"), "1,200.00"),
	]
	rent = [("booking", _("Booking"), "BK-2026-0031"), ("qty", _("Quantity"), "1")]
	overage = [
		("start_reading", _("Start reading"), "40,210"),
		("end_reading", _("End reading"), "46,950"),
		("used", _("Used in the period"), "6,740"),
		("allowance", _("Allowance"), "5,000"),
		("extra", _("Extra use"), "1,740"),
		("rate", _("Rate per unit"), "0.35"),
		("meter_unit", _("Meter unit"), _("Pages")),
	]
	return [
		{"name": n, "label": label, "sample": s}
		for n, label, s in common + (rent if kind == "rent" else overage)
	]


def default_template(kind: str) -> str:
	"""What a template starts from in the builder (the same wording the built-in lines carry)."""
	if kind == "rent":
		return "{item} {unit} {period}"
	return _(
		"Over-use {period}: {start_reading} to {end_reading} {meter_unit}, allowance {allowance}, extra {extra}"
	)


def render(template: str, ctx: dict) -> str:
	"""Fill a template. Names the context does not know stay as typed."""

	def sub(m):
		key = m.group(1)
		if key not in ctx:
			return m.group(0)
		value = ctx[key]
		return "" if value is None else str(value)

	return re.sub(r"\s+", " ", _TOKEN.sub(sub, template or "")).strip()


def unknown(template: str, kind: str) -> list[str]:
	known = {p["name"] for p in placeholders(kind)}
	return sorted({n for n in _TOKEN.findall(template or "") if n not in known})


def preview(template: str, kind: str) -> dict:
	"""A template filled with sample values, and the names in it that no line uses."""
	ctx = {p["name"]: p["sample"] for p in placeholders(kind)}
	return {"text": render(template, ctx), "unknown": unknown(template, kind)}


def template_for(kind: str, contract: str | None = None, rental_type: str | None = None) -> str:
	field = f"{kind}_line_template"
	if contract:
		value = frappe.db.get_value("Rental Contract", contract, field)
		if value and value.strip():
			return value
		rental_type = rental_type or frappe.db.get_value("Rental Contract", contract, "rental_type")
	if rental_type:
		value = frappe.db.get_value("Rental Type", rental_type, field)
		if value and value.strip():
			return value
	value = frappe.db.get_single_value("Rental Settings", field)
	return value if value and value.strip() else ""


def item_for(kind: str, contract: str | None = None, rental_type: str | None = None) -> str | None:
	"""The mapped ERPNext Item for rent or over-use lines, or None when nothing is mapped."""
	field = f"{kind}_item"
	if contract:
		value = frappe.db.get_value("Rental Contract", contract, field)
		if value:
			return value
		rental_type = rental_type or frappe.db.get_value("Rental Contract", contract, "rental_type")
	if rental_type:
		return frappe.db.get_value("Rental Type", rental_type, field) or None
	return None


def unit_facts(unit: str | None) -> dict:
	if not unit:
		return {}
	row = frappe.db.get_value(
		"Rental Unit", unit, ["unit_name", "brand", "model_name", "serial_no", "print_type"], as_dict=True
	)
	if not row:
		return {"unit": unit}
	brand = row.brand and (frappe.db.get_value("Rental Brand", row.brand, "brand_name") or row.brand)
	return {
		"unit": row.unit_name or unit,
		"brand": brand or "",
		"model": row.model_name or "",
		"serial": row.serial_no or "",
		"print_type": _(row.print_type) if row.print_type else "",
	}


def _site(contract: str | None, unit: str | None) -> str:
	if not (contract and unit):
		return ""
	return (
		frappe.db.get_value(
			"Rental Contract Allocation",
			{"parent": contract, "rental_unit": unit, "site": ["is", "set"]},
			"site",
		)
		or ""
	)


def _period(a, b) -> str:
	return _("{0} to {1}").format(a, b) if a or b else ""


def rent_context(booking, line, period_from=None, period_to=None) -> dict:
	"""Placeholder values of one rent line of a booking, for the Sales Order and the period invoices."""
	a = period_from or getattr(booking, "from_datetime", None)
	b = period_to or getattr(booking, "to_datetime", None)
	a, b = (str(a)[:10] if a else ""), (str(b)[:10] if b else "")
	contract = booking.get("rental_contract")
	ctx = unit_facts(line.get("rental_unit"))
	ctx.update(
		item=line.get("rental_item") or "",
		contract=contract or "",
		booking=booking.name or "",
		customer=booking.customer or "",
		site=_site(contract, line.get("rental_unit")),
		period_from=a,
		period_to=b,
		period=_period(a, b),
		qty=f"{flt(line.get('qty')):g}",
		amount=fmt_money(flt(line.get("amount")), currency=booking.get("currency")),
	)
	ctx.setdefault("unit", line.get("rental_unit") or "")
	return ctx


def overage_context(contract, row: dict, unit: str | None = None) -> dict:
	"""Placeholder values of an over-use line. ``row`` is a ``meter_periods.report`` result or one entry of its units."""
	ctx = unit_facts(unit)
	ctx.update(
		item=ctx.get("model") or "",
		contract=contract.name,
		customer=contract.customer,
		site=_site(contract.name, unit),
		period_from=str(row["start"]),
		period_to=str(row["end"]),
		period=_period(row["start"], row["end"]),
		amount=fmt_money(flt(row["amount"]), currency=contract.currency),
		start_reading=f"{flt(row['from_reading']):g}",
		end_reading=f"{flt(row['to_reading']):g}",
		used=f"{flt(row['used']):g}",
		allowance=f"{flt(row['allowance']):g}",
		extra=f"{flt(row['extra']):g}",
		rate=f"{flt(row.get('rate')):g}",
		meter_unit=row.get("meter_unit") or "",
	)
	ctx.setdefault("unit", "")
	return ctx
