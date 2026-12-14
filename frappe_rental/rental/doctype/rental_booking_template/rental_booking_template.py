from frappe.model.document import Document

from frappe_rental.services.orders import templates


class RentalBookingTemplate(Document):
	def validate(self):
		templates.validate_definition(self)
