from frappe.model.document import Document

from frappe_rental.services import automation


class RentalAutomationRule(Document):
	def validate(self):
		automation.validate_definition(self)
