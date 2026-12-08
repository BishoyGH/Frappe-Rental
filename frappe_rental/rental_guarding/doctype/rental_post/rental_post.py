from frappe.model.document import Document


class RentalPost(Document):
	def validate(self):
		from frappe_rental.services.guarding import guarding

		guarding.validate_post(self)
