from frappe.model.document import Document

from frappe_rental.services import scheduled_reports


class RentalScheduledReport(Document):
	def validate(self):
		scheduled_reports.validate(self)
