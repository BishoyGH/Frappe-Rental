from frappe.model.document import Document


class RentalShift(Document):
	def validate(self):
		from frappe_rental.services import guarding

		guarding.validate_shift(self)
