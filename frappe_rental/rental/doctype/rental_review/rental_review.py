from frappe.model.document import Document

from frappe_rental.services.core import reviews


class RentalReview(Document):
	def validate(self):
		reviews.validate_review(self)
