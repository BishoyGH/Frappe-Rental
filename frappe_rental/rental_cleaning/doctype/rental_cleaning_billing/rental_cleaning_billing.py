from frappe.model.document import Document


class RentalCleaningBilling(Document):
	def validate(self):
		from frappe_rental.services.cleaning import cleaning

		cleaning.validate_billing(self)
