"""Record-creating POST calls take an idempotency key (F187)."""

from frappe.tests.utils import FrappeTestCase

from frappe_rental.tests.test_security import methods

CREATING = {
	"booking.create",
	"booking.create_from_template",
	"booking.rebook",
	"booking.add_note",
	"booking.checkout",
	"booking.checkin",
	"checkout.start",
	"payment.create_request",
	"waitlist.add",
	"contract.request_service",
	"portal.buy_addon",
	"timesheets.log_time",
}


class TestIdempotentPosts(FrappeTestCase):
	def test_creating_calls_are_idempotent(self):
		seen = {name: decs for name, decs in methods() if name in CREATING}
		self.assertEqual(set(seen), CREATING)
		for name, decs in seen.items():
			self.assertIn("idempotent", decs, f"{name} creates records and needs @idempotent")
