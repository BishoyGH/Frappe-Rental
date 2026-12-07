from frappe.model.document import Document

from frappe_rental.services import promo


class RentalPromoCode(Document):
	def validate(self):
		promo.validate_definition(self)
