import frappe
from frappe.model.document import Document

from frappe_rental.services.orders import handover


class RentalHandover(Document):
	def validate(self):
		handover.validate(self)

	@frappe.whitelist()
	def complete(self):
		self.check_permission("write")
		handover.complete(self)
