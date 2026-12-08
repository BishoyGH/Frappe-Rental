from frappe.model.document import Document


class RentalShift(Document):
	def validate(self):
		from frappe_rental.services.guarding import guarding

		guarding.validate_shift(self)
