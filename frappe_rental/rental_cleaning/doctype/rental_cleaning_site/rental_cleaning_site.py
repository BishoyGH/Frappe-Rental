from frappe.model.document import Document


class RentalCleaningSite(Document):
	def validate(self):
		from frappe_rental.services.cleaning import cleaning

		cleaning.validate_site(self)
