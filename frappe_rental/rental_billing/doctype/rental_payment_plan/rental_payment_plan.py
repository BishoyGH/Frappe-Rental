from frappe.model.document import Document

from frappe_rental.services.contracts import payment_plans


class RentalPaymentPlan(Document):
	def validate(self):
		payment_plans.validate_payment_plan(self)
