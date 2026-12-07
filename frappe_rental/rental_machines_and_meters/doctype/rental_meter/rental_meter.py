import frappe
from frappe import _
from frappe.model.document import Document


class RentalMeter(Document):
	def validate(self):
		if self.rollover_limit and self.start_value and self.start_value > self.rollover_limit:
			frappe.throw(_("The start value is above the rollover limit"))
		if self.status == "Active" and not self.is_new():
			return
		if self.is_new() and self.status == "Active":
			other = frappe.db.count(
				"Rental Meter", {"rental_unit": self.rental_unit, "status": "Active", "kind": self.kind}
			)
			if other:
				frappe.throw(
					_("{0} already has an active {1} meter. Replace it instead.").format(
						self.rental_unit, self.kind
					)
				)

	def on_trash(self):
		if frappe.db.exists("Rental Meter Reading", {"meter": self.name}):
			frappe.throw(_("A meter with readings cannot be deleted. Retire it instead."))
