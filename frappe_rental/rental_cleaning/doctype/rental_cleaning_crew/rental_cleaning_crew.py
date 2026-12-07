from frappe.model.document import Document


class RentalCleaningCrew(Document):
	def validate(self):
		from frappe_rental.services import cleaning

		cleaning.validate_crew(self)
