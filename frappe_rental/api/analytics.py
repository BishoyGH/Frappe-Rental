"""Analytics API (F127 to F135): management reports for the staff app. Read-only."""

import frappe
from frappe import _

from frappe_rental.permissions import require_staff
from frappe_rental.services.contracts import contract_profit
from frappe_rental.services.operations import analytics, maintenance_costs


def _need(doctype: str) -> None:
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def source_performance(from_date: str, to_date: str) -> list[dict]:
	_need("Rental Booking")
	return analytics.source_performance(from_date, to_date)


@frappe.whitelist(methods=["GET", "POST"])
def lost_bookings(from_date: str, to_date: str) -> list[dict]:
	_need("Rental Booking")
	return analytics.cancellations(from_date, to_date)


@frappe.whitelist(methods=["GET", "POST"])
def damage_cost(from_date: str, to_date: str, group_by: str = "rental_unit") -> list[dict]:
	_need("Rental Damage Report")
	return analytics.damage_cost(from_date, to_date, group_by)


@frappe.whitelist(methods=["GET", "POST"])
def deposit_aging() -> list[dict]:
	_need("Rental Deposit")
	return analytics.deposit_aging()


@frappe.whitelist(methods=["GET", "POST"])
def tax_summary(from_date: str, to_date: str, company: str | None = None) -> list[dict]:
	_need("Sales Invoice")
	return analytics.tax_summary(from_date, to_date, company)


@frappe.whitelist(methods=["GET", "POST"])
def stay_kpis(
	from_date: str, to_date: str, rental_type: str | None = None, company: str | None = None
) -> dict:
	_need("Rental Booking")
	_need("Sales Invoice")
	return analytics.stay_kpis(from_date, to_date, rental_type, company)


@frappe.whitelist(methods=["GET", "POST"])
def year_over_year(from_date: str, to_date: str, company: str | None = None) -> dict:
	_need("Sales Invoice")
	return analytics.year_over_year(from_date, to_date, company)


@frappe.whitelist(methods=["GET", "POST"])
def staff_performance(from_date: str, to_date: str) -> list[dict]:
	_need("Rental Booking")
	_need("Rental Handover")
	return analytics.staff_performance(from_date, to_date)


@frappe.whitelist(methods=["GET", "POST"])
def forecast(from_date: str | None = None, days: int = 90) -> list[dict]:
	_need("Rental Booking")
	return analytics.forecast(from_date, int(days))


@frappe.whitelist(methods=["GET", "POST"])
def repeat_customers(from_date: str, to_date: str) -> dict:
	_need("Rental Booking")
	return analytics.repeat_customers(from_date, to_date)


@frappe.whitelist(methods=["GET", "POST"])
def utilisation_heatmap(from_date: str, to_date: str, rental_type: str | None = None) -> list[dict]:
	_need("Rental Booking")
	return analytics.utilisation_heatmap(from_date, to_date, rental_type)


@frappe.whitelist(methods=["GET", "POST"])
def booking_funnel(from_date: str, to_date: str) -> list[dict]:
	_need("Rental Event Log")
	return analytics.booking_funnel(from_date, to_date)


@frappe.whitelist(methods=["GET", "POST"])
def price_vs_demand(from_date: str, to_date: str, rental_type: str | None = None) -> list[dict]:
	_need("Rental Booking")
	return analytics.price_vs_demand(from_date, to_date, rental_type)


@frappe.whitelist(methods=["GET", "POST"])
def margin(from_date: str, to_date: str, company: str | None = None) -> list[dict]:
	"""Margin per unit: revenue minus cleaning, maintenance and damage cost (F133)."""
	_need("Rental Unit")
	_need("Sales Invoice")
	return analytics.margin(from_date, to_date, company)


@frappe.whitelist(methods=["GET", "POST"])
def unit_cost_of_ownership(unit: str, company: str | None = None) -> dict:
	"""Total cost of ownership of one unit against its revenue (F230)."""
	_need("Rental Unit")
	_need("Sales Invoice")
	return analytics.total_cost_of_ownership(unit, company)


@frappe.whitelist(methods=["GET", "POST"])
def maintenance_cost(from_date: str, to_date: str, unit: str | None = None) -> dict:
	"""Cost of finished maintenance work by unit and by month (F220)."""
	require_staff()
	return {
		"by_unit": maintenance_costs.by_unit(from_date, to_date),
		"by_month": maintenance_costs.by_month(from_date, to_date, unit),
	}


@frappe.whitelist(methods=["GET", "POST"])
def contract_profitability(from_date: str, to_date: str, contract: str | None = None) -> dict | list:
	"""F333: one contract with its monthly trend, or every contract with activity, worst margin first."""
	_need("Rental Contract")
	if contract:
		return contract_profit.report(contract, from_date, to_date)
	return contract_profit.overview(from_date, to_date)
