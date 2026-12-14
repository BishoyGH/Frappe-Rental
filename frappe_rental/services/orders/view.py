"""What the staff order screen shows for one Rental Order."""

import frappe

LINE_FIELDS = (
	"row_key",
	"rental_item",
	"rental_unit",
	"kind",
	"model",
	"qty",
	"request_status",
	"from_datetime",
	"to_datetime",
	"amount",
	"returned_on",
)


def detail(doc) -> dict:
	data = doc.as_dict()
	data["requires_contract"] = (
		frappe.get_cached_value("Rental Type", doc.rental_type, "requires_contract") or 0
	)
	data["lines"] = [{k: row.get(k) for k in LINE_FIELDS} for row in doc.lines]
	data["schedule"] = [row.as_dict() for row in doc.schedule]
	data["handovers"] = frappe.get_list(
		"Rental Handover",
		filters={"rental_order": doc.name},
		fields=["name", "handover_type", "status", "handover_on"],
		order_by="creation desc",
	)
	return data
