from frappe.model.document import Document

from frappe_rental.services.machines import metering


class RentalMeterReading(Document):
	def validate(self):
		metering.validate_reading(self)


def on_doctype_update():
	from frappe_rental.services.setup import indexes

	indexes.apply("Rental Meter Reading")
