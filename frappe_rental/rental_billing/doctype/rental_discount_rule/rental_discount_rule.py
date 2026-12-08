from frappe.model.document import Document

from frappe_rental.services.core import discount_rules


class RentalDiscountRule(Document):
	def validate(self):
		discount_rules.validate_definition(self)
