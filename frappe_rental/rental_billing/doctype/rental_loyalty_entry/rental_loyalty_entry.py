from frappe.model.document import Document

from frappe_rental.services.core import loyalty


class RentalLoyaltyEntry(Document):
	def validate(self):
		loyalty.validate_loyalty_entry(self)
