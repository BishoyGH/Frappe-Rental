import frappe
from frappe.model.document import Document

from frappe_rental.services.core import cancellation
from frappe_rental.services.orders import lifecycle, lines, order, renewal


class RentalOrder(Document):
	def validate(self):
		order.validate(self)

	def on_update(self):
		lifecycle.on_update(self)

	def on_trash(self):
		lifecycle.on_trash(self)

	# Buttons on the form. Every method checks permission, then calls the service.

	@frappe.whitelist()
	def hold(self):
		self.check_permission("write")
		lifecycle.place_hold(self)

	@frappe.whitelist()
	def confirm(self):
		self.check_permission("write")
		lifecycle.confirm(self)

	@frappe.whitelist()
	def sign(self, signed_by: str | None = None):
		self.check_permission("write")
		lifecycle.sign(self, signed_by)

	@frappe.whitelist()
	def bill_timesheets(self):
		"""Queue the hours logged on this order's Timesheets as charges (guard posts)."""
		self.check_permission("write")
		from frappe_rental.services.orders import visits

		return visits.bill_timesheets(self.name)

	@frappe.whitelist()
	def complete(self):
		self.check_permission("write")
		lifecycle.complete(self)

	@frappe.whitelist()
	def cancel_order(self, by: str = "customer"):
		self.check_permission("write")
		return lifecycle.cancel(self, by)

	@frappe.whitelist()
	def cancellation_preview(self, by: str = "customer"):
		self.check_permission("read")
		return cancellation.preview(self, by)

	@frappe.whitelist()
	def renew(self, term_months=None, increase_percent=None):
		self.check_permission("write")
		return renewal.renew(self, term_months, increase_percent)

	@frappe.whitelist()
	def assign_unit(self, row_key: str, unit: str):
		self.check_permission("write")
		lines.assign(self, row_key, unit)

	@frappe.whitelist()
	def start_line(self, row_key: str):
		self.check_permission("write")
		lines.start(self, row_key)

	@frappe.whitelist()
	def cancel_request(self, row_key: str):
		self.check_permission("write")
		lines.cancel_request(self, row_key)


def on_doctype_update():
	from frappe_rental.services.setup import indexes

	indexes.apply("Rental Order")
	indexes.apply("Rental Order Line")
