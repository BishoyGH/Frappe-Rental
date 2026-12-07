from frappe.model.document import Document


class RentalGuardEquipment(Document):
	def validate(self):
		from frappe_rental.services import guarding

		guarding.validate_guard_equipment(self)
