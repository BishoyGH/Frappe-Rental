from frappe.model.document import Document

from frappe_rental.services.core import inspections
from frappe_rental.services.operations import housekeeping


class RentalHousekeepingTask(Document):
	def before_insert(self):
		inspections.apply_template(self)

	def validate(self):
		inspections.validate_done(self)

	def on_update(self):
		housekeeping.on_task_update(self)


def on_doctype_update():
	from frappe_rental.services.setup import indexes

	indexes.apply("Rental Housekeeping Task")
