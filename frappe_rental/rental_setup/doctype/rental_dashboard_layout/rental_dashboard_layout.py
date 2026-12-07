from frappe.model.document import Document

from frappe_rental.services import dashboards


class RentalDashboardLayout(Document):
	def before_validate(self):
		dashboards.set_key(self)

	def validate(self):
		dashboards.validate_doc(self)
