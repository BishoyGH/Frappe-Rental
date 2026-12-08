"""Machines and metered use reports and cards."""

import frappe
from frappe.utils import flt

from frappe_rental.services.machines import meter_periods, metering
from frappe_rental.services.operations import reports
from frappe_rental.services.operations.report_packs.registry import _col, kpi, report


# ---------------------------------------------------------------- machines and metered use
@report(
	"machines.allowance",
	"machines",
	"Usage against allowance",
	_col(
		("contract", "Contract", "Data"),
		("used", "Used", "Float"),
		("allowance", "Allowance", "Float"),
		("percent", "Used %", "Percent"),
		("extra", "Extra", "Float"),
	),
	"Rental Contract",
)
def _m_allowance(types, start, end) -> list[dict]:
	return [
		{
			"contract": r["contract"],
			"used": flt(r["used"]),
			"allowance": flt(r["allowance"]),
			"percent": flt(r["percent"], 1),
			"extra": flt(r["extra"]),
		}
		for r in meter_periods.overview()
	]


@report(
	"machines.overage",
	"machines",
	"Over-use to bill",
	_col(
		("contract", "Contract", "Data"),
		("extra", "Extra use", "Float"),
		("amount", "To bill", "Currency"),
		("currency", "Currency", "Data"),
	),
	"Rental Contract",
)
def _m_overage(types, start, end) -> list[dict]:
	return [
		{
			"contract": r["contract"],
			"extra": flt(r["extra"]),
			"amount": flt(r["amount"], 2),
			"currency": r.get("currency"),
		}
		for r in meter_periods.overview()
		if flt(r["extra"]) > 0
	]


@report(
	"machines.readings_due",
	"machines",
	"Readings due",
	_col(
		("contract", "Contract", "Data"),
		("unit", "Unit", "Data"),
		("last", "Last reading", "Date"),
		("days", "Days ago", "Int"),
	),
	"Rental Meter Reading",
)
def _m_due(types, start, end) -> list[dict]:
	return [
		{"contract": r["contract"], "unit": r["unit"], "last": r["last"], "days": r["days"]}
		for r in meter_periods.missed_readings()
	]


@report(
	"machines.hours",
	"machines",
	"Use per machine",
	_col(
		("label", "Meter", "Data"),
		("unit", "Unit", "Data"),
		("meter_unit", "Measured in", "Data"),
		("used", "Used", "Float"),
	),
	"Rental Meter Reading",
)
def _m_hours(types, start, end) -> list[dict]:
	rows = metering.usage_rows(from_date=start, to_date=end)
	return [
		{"label": r["label"], "unit": r["unit"], "meter_unit": r["meter_unit"], "used": flt(r["used"])}
		for r in rows
		if flt(r["used"]) > 0
	]


@report(
	"machines.utilisation",
	"machines",
	"Utilisation of metered machines",
	_col(
		("unit", "Unit", "Data"),
		("type", "Rental type", "Data"),
		("booked_hours", "Booked hours", "Float"),
		("percent", "Utilisation %", "Percent"),
	),
	"Rental Unit",
)
def _m_utilisation(types, start, end) -> list[dict]:
	metered = set(frappe.get_all("Rental Meter", filters={"status": "Active"}, pluck="rental_unit"))
	rows = reports.occupancy(f"{start} 00:00:00", f"{end} 23:59:59")
	return sorted(
		(
			{
				"unit": r["name"],
				"type": r["rental_type"],
				"booked_hours": r["booked_hours"],
				"percent": r["occupancy_pct"],
			}
			for r in rows
			if r["name"] in metered
		),
		key=lambda r: -r["percent"],
	)


@kpi("machines.near_limit", "machines", "Contracts near their limit", "Rental Contract")
def _m_near(types) -> int:
	return sum(1 for r in meter_periods.overview() if r.get("near_limit"))


@kpi("machines.readings_due", "machines", "Readings due", "Rental Meter Reading")
def _m_due_count(types) -> int:
	return len(meter_periods.missed_readings())


@kpi("machines.overage", "machines", "Over-use to bill", "Rental Contract", "money")
def _m_over_total(types) -> float:
	return flt(sum(flt(r["amount"]) for r in meter_periods.overview() if flt(r["extra"]) > 0), 2)


@kpi("machines.metered", "machines", "Active meters", "Rental Meter")
def _m_meters(types) -> int:
	return frappe.db.count("Rental Meter", {"status": "Active"})
