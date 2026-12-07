from frappe.model.document import Document


class RentalIncident(Document):
	def validate(self):
		from frappe_rental.services import guarding

		guarding.validate_incident(self)
