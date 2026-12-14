import frappe
from frappe.model.document import Document

from frappe_rental.services.orders import handover


class RentalHandover(Document):
	def validate(self):
		handover.validate(self)

	@frappe.whitelist()
	def complete(self):
		self.check_permission("write")
		handover.complete(self)


@frappe.whitelist()
def create_and_complete(
	order_name: str,
	handover_type: str,
	units: str | list,
	checks: str | list | None = None,
	signed_by: str | None = None,
	signature: str | None = None,
	notes: str | None = None,
) -> dict:
	"""Create and complete a handover. `units` rows: rental_unit, condition, meter_reading, notes."""
	frappe.has_permission("Rental Handover", "create", throw=True)
	frappe.get_doc("Rental Order", order_name).check_permission("write")  # a handover changes the order
	return handover.create_and_complete(
		order_name,
		handover_type,
		frappe.parse_json(units) or [],
		frappe.parse_json(checks) or [],
		signed_by,
		signature,
		notes,
	)
