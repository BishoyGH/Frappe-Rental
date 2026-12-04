from frappe.model.document import Document


class RentalWebhook(Document):
	def validate(self):
		from frappe_rental.services import webhooks

		webhooks.validate(self)
