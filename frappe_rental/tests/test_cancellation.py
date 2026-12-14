"""Cancellation engine (T26): tier boundaries (pure). Cancelling an order is tested in test_order_lines."""

from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core.cancellation import compute

TIERS = [
	{"hours_before_start": 168, "refund_percent": 100, "fee": 0},
	{"hours_before_start": 48, "refund_percent": 50, "fee": 10},
	{"hours_before_start": 0, "refund_percent": 0, "fee": 0},
]


class TestCompute(FrappeTestCase):
	def test_tier_boundaries(self):
		cases = [
			(200, 100, 0),  # well before: full
			(168, 100, 0),  # exactly at the threshold: that tier
			(167.99, 50, 10),
			(48, 50, 10),
			(47.5, 0, 0),
			(0, 0, 0),
			(-5, None, None),  # after start: no tier met, nothing back
		]
		for hours, pct, fee in cases:
			r = compute(TIERS, hours, total=1000, paid=1000)
			with self.subTest(hours=hours):
				if pct is None:
					self.assertEqual((r["refund"], r["kept"]), (0, 1000))
				else:
					self.assertEqual((r["refund_percent"], r["fee"]), (pct, fee))
					self.assertEqual(r["kept"], min(1000 * (100 - pct) / 100 + fee, 1000))

	def test_money(self):
		r = compute(TIERS, 50, total=1000, paid=1000)
		self.assertEqual((r["kept"], r["refund"], r["amount_due"]), (510, 490, 0))
		r = compute(TIERS, 50, total=1000, paid=200)
		self.assertEqual((r["refund"], r["amount_due"]), (0, 310))

	def test_provider_cancel_refunds_all(self):
		r = compute(TIERS, 1, total=1000, paid=1000, by="provider")
		self.assertEqual((r["refund"], r["kept"], r["fee"]), (1000, 0, 0))

	def test_no_policy_refunds_all(self):
		self.assertEqual(compute(None, 1, total=300, paid=300)["refund"], 300)

	def test_fee_capped_at_total(self):
		self.assertEqual(
			compute([{"hours_before_start": 0, "refund_percent": 100, "fee": 500}], 1, 100, 100)["kept"], 100
		)
