from frappe.model.document import Document


class RentalIncident(Document):
	def validate(self):
		from frappe_rental.services.guarding import guarding

		guarding.validate_incident(self)
