"""Customer-specific price overrides on contracts (F239)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from frappe_rental.services.core import booking as booking_service
from frappe_rental.services.core import pricing
from frappe_rental.tests import test_calloff as t43

CARD = {
	"currency": "USD",
	"rounding_mode": "Per started unit",
	"rates": [{"time_unit": "Day", "rate": 100}, {"time_unit": "Hour", "rate": 20}],
	"charges": [],
}
REQUEST = {"from_datetime": "2026-03-01 10:00", "to_datetime": "2026-03-03 10:00", "timezone": "UTC"}


class TestContractPrices(FrappeTestCase):
	def test_unit_specific_override_wins_over_generic(self):
		req = {**REQUEST, "rate_overrides": [{"rate": 90}, {"time_unit": "Day", "rate": 70}]}
		out = pricing.quote(req, CARD)
		self.assertEqual((out["time_unit"], out["rate"], out["base_amount"]), ("Day", 70, 140))
		generic = pricing.quote({**REQUEST, "rate_overrides": [{"rate": 90}]}, CARD)
		self.assertEqual(generic["base_amount"], 180)
		other_unit = pricing.quote({**REQUEST, "rate_overrides": [{"time_unit": "Week", "rate": 1}]}, CARD)
		self.assertEqual(other_unit["base_amount"], 200)


class TestContractPriceBookings(t43.TestCalloff):
	def test_booking_uses_contract_rate_only_while_active(self):
		unit = self.unit()
		item = frappe.db.get_value("Rental Unit", unit, "rental_item")
		doc = self.active([{"allocation_type": "Category", "rental_item": item, "qty": 5}])
		doc.append("price_overrides", {"rental_item": item, "rate": 25})
		doc.save()
		b = self.booking(doc, doc.allocations[0].name, unit=unit)
		self.assertEqual(flt(b.lines[0].rate), 25)
		self.assertEqual(booking_service.contract_overrides(doc.name, "No Such Item"), [])
		frappe.db.set_value("Rental Contract", doc.name, "status", "Suspended")
		self.assertEqual(booking_service.contract_overrides(doc.name, item), [])
		self.assertEqual(booking_service.contract_overrides(None, item), [])
