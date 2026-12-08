"""Rental Meter Usage (F274): use per meter between two dates. Logic in services.metering."""

from frappe import _

from frappe_rental.services.machines import metering


def execute(filters=None):
	f = filters or {}
	rows = metering.usage_rows(f.get("contract"), f.get("unit"), f.get("from_date"), f.get("to_date"))
	columns = [
		{"fieldname": "label", "label": _("Meter"), "fieldtype": "Data", "width": 180},
		{
			"fieldname": "unit",
			"label": _("Unit"),
			"fieldtype": "Link",
			"options": "Rental Unit",
			"width": 140,
		},
		{"fieldname": "kind", "label": _("Kind"), "fieldtype": "Data", "width": 100},
		{"fieldname": "from_reading", "label": _("From reading"), "fieldtype": "Float", "width": 120},
		{"fieldname": "to_reading", "label": _("To reading"), "fieldtype": "Float", "width": 120},
		{"fieldname": "used", "label": _("Used"), "fieldtype": "Float", "width": 100},
		{"fieldname": "meter_unit", "label": _("Unit of measure"), "fieldtype": "Data", "width": 100},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 90},
	]
	return columns, rows
