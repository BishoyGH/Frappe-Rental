from frappe.utils.nestedset import NestedSet

from frappe_rental.services.core import unit as unit_service
from frappe_rental.services.machines import machines


class RentalUnit(NestedSet):
	nsm_parent_field = "parent_rental_unit"

	def validate(self):
		unit_service.validate_unit(self)
		machines.fill_unit_from_model(self)

	def after_insert(self):
		unit_service.set_default_barcode(self)
