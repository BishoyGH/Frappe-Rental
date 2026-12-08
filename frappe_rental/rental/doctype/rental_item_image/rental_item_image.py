import frappe
from frappe import _
from frappe.model.document import Document

from frappe_rental.services.core import media


class RentalItemImage(Document):
	def validate(self):
		if self.media_type in ("Video", "360 image"):
			if not self.embed_url:
				frappe.throw(_("Row {0}: enter an embed URL for {1}").format(self.idx, self.media_type))
			self.embed_url = media.embed_url(self.embed_url)
		else:
			self.embed_url = None
