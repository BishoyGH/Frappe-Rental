from frappe.model.document import Document

from frappe_rental.services import demand_pricing


class RentalRateAgreement(Document):
	def validate(self):
		demand_pricing.validate_agreement(self)
