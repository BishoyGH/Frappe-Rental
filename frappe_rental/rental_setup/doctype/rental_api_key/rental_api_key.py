from frappe.model.document import Document


class RentalAPIKey(Document):
	def validate(self):
		from frappe_rental.services import api_keys

		api_keys.validate(self)
