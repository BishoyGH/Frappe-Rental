from frappe.model.document import Document

from frappe_rental.services.core import booking_templates


class RentalBookingTemplate(Document):
	def validate(self):
		booking_templates.validate_definition(self)
