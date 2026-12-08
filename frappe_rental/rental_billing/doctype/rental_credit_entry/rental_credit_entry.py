from frappe.model.document import Document

from frappe_rental.services.core import credit


class RentalCreditEntry(Document):
	def validate(self):
		credit.validate_credit_entry(self)
