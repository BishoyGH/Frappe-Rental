from frappe.model.document import Document

from frappe_rental.services.core import referrals


class RentalReferral(Document):
	def validate(self):
		referrals.validate_referral(self)
