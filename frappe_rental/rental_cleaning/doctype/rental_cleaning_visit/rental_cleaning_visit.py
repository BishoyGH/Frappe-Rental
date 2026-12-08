from frappe.model.document import Document


class RentalCleaningVisit(Document):
	def validate(self):
		from frappe_rental.services.cleaning import cleaning

		cleaning.validate_visit(self)
