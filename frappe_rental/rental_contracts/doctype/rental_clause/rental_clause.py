from frappe.model.document import Document

from frappe_rental.services.contracts import clause_versions, terms


class RentalClause(Document):
	def validate(self):
		terms.validate_jinja(self.body)
		clause_versions.on_validate(self)

	def on_update(self):
		clause_versions.on_update(self)
