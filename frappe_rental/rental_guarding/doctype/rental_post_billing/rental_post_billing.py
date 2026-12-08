from frappe.model.document import Document


class RentalPostBilling(Document):
	def validate(self):
		from frappe_rental.services.guarding import guard_billing

		guard_billing.validate_billing(self)
