from frappe.model.document import Document

from frappe_rental.services import quotes


class RentalQuote(Document):
	def validate(self):
		quotes.validate_quote(self)
