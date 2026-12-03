from frappe.model.document import Document

from frappe_rental.services import maintenance


class RentalMaintenancePlan(Document):
	def validate(self):
		maintenance.validate(self)
