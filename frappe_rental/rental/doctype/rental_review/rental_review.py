from frappe.model.document import Document

from frappe_rental.services import reviews


class RentalReview(Document):
	def validate(self):
		reviews.validate_review(self)
