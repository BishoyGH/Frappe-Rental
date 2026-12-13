from frappe.model.document import Document
from frappe.model.naming import make_autoname

from frappe_rental.services.core import rental_item as rental_item_service


class RentalItem(Document):
	def autoname(self):
		self.name = make_autoname("RI-.#####", doc=self)

	def validate(self):
		if not self.image and self.images:
			self.image = self.images[0].image

	def on_update(self):
		rental_item_service.sync_item(self)
