from frappe.model.document import Document


class RentalCleaningBilling(Document):
	def validate(self):
		from frappe_rental.services import cleaning

		cleaning.validate_billing(self)
