import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime

from frappe_rental.services.core import cancellation
from frappe_rental.services.orders import handover, lifecycle, lines, order, renewal
from frappe_rental.services.orders import view as orders_view

CANCELLED_BY = ("customer", "provider")


def _by(by: str) -> str:
	if by not in CANCELLED_BY:
		frappe.throw(_("Unknown action"))
	return by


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
	def detail(self):
		"""Everything the order screen shows: the order, its lines, schedule and handovers."""
		self.check_permission("read")
		return orders_view.detail(self)

	@frappe.whitelist()
	def handover_form(self, handover_type: str = "Check-out"):
		"""Units a handover of this order can cover, with the checks to tick."""
		self.check_permission("read")
		return handover.form(self, handover_type)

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
		return lifecycle.cancel(self, _by(by))

	@frappe.whitelist()
	def cancellation_preview(self, by: str = "customer"):
		self.check_permission("read")
		return cancellation.preview(self, _by(by))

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


@frappe.whitelist()
def book(
	customer: str,
	rental_type: str,
	start: str,
	end: str,
	rental_item: str | None = None,
	rental_unit: str | None = None,
	qty: float = 1,
	mode: str = "draft",
) -> dict:
	"""Create a Rental Order from the booking screen; mode is draft, hold or confirm."""
	frappe.has_permission("Rental Order", "create", throw=True)
	if mode not in ("draft", "hold", "confirm"):
		frappe.throw(_("Choose draft, hold or confirm"))
	if not (customer and rental_type and (rental_item or rental_unit)):
		frappe.throw(_("Choose a customer, a type and what is rented"))
	line = {"rental_item": rental_item, "qty": flt(qty) or 1}
	if rental_unit:
		line["rental_unit"] = rental_unit
		line["rental_item"] = rental_item or frappe.db.get_value("Rental Unit", rental_unit, "rental_item")
	doc = frappe.get_doc(
		{
			"doctype": "Rental Order",
			"customer": customer,
			"rental_type": rental_type,
			"start_datetime": get_datetime(start),
			"end_datetime": get_datetime(end),
			"lines": [line],
		}
	)
	doc.insert()
	if mode == "hold":
		doc.hold()
	elif mode == "confirm":
		if frappe.get_cached_doc("Rental Type", rental_type).requires_hold:
			doc.hold()
		doc.confirm()
	doc.reload()
	return {"name": doc.name, "status": doc.status, "grand_total": doc.grand_total}


def on_doctype_update():
	from frappe_rental.services.setup import indexes

	indexes.apply("Rental Order")
	indexes.apply("Rental Order Line")
