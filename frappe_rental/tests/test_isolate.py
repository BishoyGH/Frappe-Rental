"""One failing record must not stop or roll back the rest of a scheduler loop."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.guarding import guard_billing
from frappe_rental.services.setup import isolate
from frappe_rental.tests.test_contracts import make_contract
from frappe_rental.tests.test_guarding import post


class TestIsolate(FrappeTestCase):
	def test_failure_is_rolled_back_and_logged(self):
		def boom():
			frappe.get_doc({"doctype": "Note", "title": "isolate-test", "content": "x"}).insert()
			raise ValueError("bad")

		ok, result = isolate.call("unit test", boom)
		self.assertEqual((ok, result), (False, None))
		self.assertFalse(frappe.db.exists("Note", {"title": "isolate-test"}))
		self.assertEqual(isolate.call("fine", lambda: 7), (True, 7))

	def test_guard_billing_goes_on_after_a_failing_post(self):
		frappe.set_user("Administrator")
		for dt in ("Rental Post Billing", "Rental Shift", "Rental Post", "Rental Guard"):
			frappe.db.delete(dt)
		contract = make_contract().name
		first = post("TI First", contract=contract, rate=100).name
		second = post("TI Second", contract=contract, rate=100).name
		real = guard_billing.bill
		seen = []

		def flaky(p, *a, **kw):
			if p == first:
				raise ValueError("bad post")
			seen.append(p)
			return real(p, *a, **kw)

		with patch.object(guard_billing, "bill", flaky):
			done = guard_billing.run("2031-04-05")
		self.assertEqual(seen, [second])
		self.assertEqual(done, 1)
		self.assertTrue(frappe.db.exists("Rental Post Billing", {"post": second}))
