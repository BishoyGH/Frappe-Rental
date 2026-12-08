from frappe.model.document import Document

from frappe_rental.services.billing import billable_events


class RentalBillableEvent(Document):
	def validate(self):
		billable_events.validate(self)


def on_doctype_update():
	from frappe_rental.services.setup import indexes

	indexes.apply("Rental Billable Event")
