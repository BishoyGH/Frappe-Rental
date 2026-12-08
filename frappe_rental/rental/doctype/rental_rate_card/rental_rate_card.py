from frappe.model.document import Document

from frappe_rental.services.billing import price_audit
from frappe_rental.services.core import rate_card as rate_card_service


class RentalRateCard(Document):
	def validate(self):
		rate_card_service.validate_rate_card(self)

	def on_update(self):
		price_audit.record(self)
