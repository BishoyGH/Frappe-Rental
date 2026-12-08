from frappe.model.document import Document


class RentalBookingLine(Document):
	pass


def on_doctype_update():
	from frappe_rental.services.setup import indexes

	indexes.apply("Rental Booking Line")
