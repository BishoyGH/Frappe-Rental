from frappe.model.document import Document

from frappe_rental.services.operations import chat_webhooks


class RentalSettings(Document):
	def validate(self):
		if self.chat_webhook_url:
			self.chat_webhook_url = chat_webhooks.validate_url(self.chat_webhook_url)
