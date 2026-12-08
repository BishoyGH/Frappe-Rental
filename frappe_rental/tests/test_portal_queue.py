"""Portal renewals (F331), meter photos (F332), contract profitability (F333), review queue (F334)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.api import contract as contract_api
from frappe_rental.api import review_queue as queue_api
from frappe_rental.services.contracts import contract_profit, renewal_requests
from frappe_rental.services.core import review_queue
from frappe_rental.services.guarding import guard_billing, guarding
from frappe_rental.tests.test_contract_views import active, portal_user
from frappe_rental.tests.test_guarding import guard, post
from frappe_rental.tests.test_staff_alerts import staff_user


class TestPortalRenewals(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_customer_asks_once_and_staff_approve(self):
		c = active()
		user = portal_user(c.customer)
		frappe.set_user(user)
		self.assertTrue(contract_api.my_contract(c.name)["can_request_renewal"])
		first = contract_api.my_request_renewal(c.name, 6, "Please keep us")
		again = contract_api.my_request_renewal(c.name, 12)
		self.assertEqual(again, {"name": first["name"], "repeat": True})
		self.assertFalse(contract_api.my_contract(c.name)["can_request_renewal"])
		with self.assertRaises(frappe.PermissionError):
			queue_api.queue()
		frappe.set_user("Administrator")
		res = renewal_requests.decide(first["name"], True)
		self.assertEqual(res["status"], "Approved")
		new = frappe.get_doc("Rental Contract", res["renewal"])
		self.assertEqual((new.renewal_of, new.status, new.renewal_term_months), (c.name, "Active", 6))
		with self.assertRaises(frappe.ValidationError):
			renewal_requests.decide(first["name"], True)  # decided once

	def test_reject_needs_a_reason_and_other_customers_are_refused(self):
		c, other = active(), active()
		frappe.set_user(portal_user(other.customer))
		with self.assertRaises(frappe.DoesNotExistError):
			contract_api.my_request_renewal(c.name)
		frappe.set_user(portal_user(c.customer))
		with self.assertRaises(frappe.ValidationError):
			contract_api.my_request_renewal(c.name, 500)
		name = contract_api.my_request_renewal(c.name)["name"]
		frappe.set_user("Administrator")
		with self.assertRaises(frappe.ValidationError):
			renewal_requests.decide(name, False)
		self.assertEqual(renewal_requests.decide(name, False, "Not now")["status"], "Rejected")
		self.assertTrue(renewal_requests.can_request(frappe.get_doc("Rental Contract", c.name)))


class TestContractProfit(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def setUp(self):
		frappe.set_user("Administrator")
		for dt in ("Rental Post Billing", "Rental Shift", "Rental Post", "Rental Guard"):
			frappe.db.delete(dt)

	def test_wages_by_month_and_margin(self):
		c = active()
		p = post("TP Profit", contract=c.name, rate=100).name
		g = guard("PG")
		frappe.db.set_value("Rental Guard", g, "rate", 10)
		for day in ("2031-03-10", "2031-04-02"):
			name = guarding.add_shift(p, day, "Day", g)
			frappe.db.set_value(
				"Rental Shift",
				name,
				{
					"status": "Done",
					"check_in": f"{day} 08:00:00",
					"check_out": f"{day} 16:00:00",
				},
			)
		self.assertEqual(guard_billing.WORKED, ("Done",))
		r = contract_profit.report(c.name, "2031-03-01", "2031-04-30")
		self.assertEqual(
			[(t["month"], t["wages"]) for t in r["trend"]], [("2031-03", 80.0), ("2031-04", 80.0)]
		)
		self.assertEqual((r["revenue"], r["wages"], r["margin"]), (0, 160.0, -160.0))
		self.assertIsNone(r["margin_pct"])
		rows = contract_profit.overview("2031-03-01", "2031-04-30")
		self.assertIn(c.name, [x["contract"] for x in rows])
		with self.assertRaises(frappe.ValidationError):
			contract_profit.report(c.name, "2031-05-01", "2031-04-30")
		frappe.set_user(staff_user("Rental Agent"))
		self.assertEqual(contract_profit.report(c.name, "2031-03-01", "2031-03-31")["wages"], 80.0)


class TestReviewQueue(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_bulk_decide_and_bulk_term(self):
		a, b = active(), active()
		frappe.set_user(portal_user(a.customer))
		ra = contract_api.my_request_renewal(a.name)["name"]
		frappe.set_user(portal_user(b.customer))
		rb = contract_api.my_request_renewal(b.name)["name"]
		frappe.set_user("Administrator")
		q = queue_api.queue("renewal")
		self.assertTrue({ra, rb} <= {r["name"] for r in q["rows"]})
		self.assertGreaterEqual(q["counts"]["renewal"], 2)
		self.assertEqual(queue_api.set_renewal_term([ra, rb], 24), {"updated": 2})
		with self.assertRaises(frappe.ValidationError):
			queue_api.set_renewal_term([ra], 0)
		items = [
			{"kind": "renewal", "name": ra},
			{"kind": "renewal", "name": ra},
			{"kind": "renewal", "name": rb},
		]
		with self.assertRaises(frappe.ValidationError):
			queue_api.decide_many(items, 0)  # a rejection needs a note
		out = queue_api.decide_many(items + [{"kind": "renewal", "name": "RRQ-NOPE"}], 1)
		self.assertEqual(out["done"], 2)
		self.assertEqual([f["name"] for f in out["failed"]], ["RRQ-NOPE"])
		for n in (ra, rb):
			new = frappe.db.get_value("Rental Renewal Request", n, "renewal")
			self.assertEqual(frappe.db.get_value("Rental Contract", new, "renewal_term_months"), 24)
		with self.assertRaises(frappe.ValidationError):
			review_queue.decide_many([], True)
		with self.assertRaises(frappe.ValidationError):
			review_queue.queue("nonsense")

	def test_agent_cannot_decide(self):
		c = active()
		frappe.set_user(portal_user(c.customer))
		name = contract_api.my_request_renewal(c.name)["name"]
		frappe.set_user(staff_user("Rental Agent"))
		out = queue_api.decide_many([{"kind": "renewal", "name": name}], 1)
		self.assertEqual(out["done"], 0)
		self.assertEqual(len(out["failed"]), 1)
		self.assertEqual(frappe.db.get_value("Rental Renewal Request", name, "status"), "Pending")
