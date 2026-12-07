from frappe.model.document import Document


class RentalGuard(Document):
	def validate(self):
		from frappe_rental.services import guarding

		guarding.validate_guard(self)
