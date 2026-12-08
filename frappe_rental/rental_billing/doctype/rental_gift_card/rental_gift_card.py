from frappe.model.document import Document

from frappe_rental.services.core import gift_cards


class RentalGiftCard(Document):
	def before_naming(self):
		gift_cards.ensure_code(self)

	def validate(self):
		gift_cards.validate_gift_card(self)
