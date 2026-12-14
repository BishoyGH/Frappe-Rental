from frappe.model.document import Document

from frappe_rental.services.orders import meters


class RentalMeterReading(Document):
	def validate(self):
		meters.validate_reading(self)

	def after_insert(self):
		meters.after_reading(self)
