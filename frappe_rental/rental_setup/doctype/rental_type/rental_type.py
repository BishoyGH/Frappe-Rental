from frappe.model.document import Document

from frappe_rental.services.core import rental_type as rental_type_service
from frappe_rental.services.core import stay_rules


class RentalType(Document):
	def validate(self):
		rental_type_service.validate_custom_fields(self)
		stay_rules.validate_type(self)

	def on_update(self):
		rental_type_service.sync_custom_fields(self)
