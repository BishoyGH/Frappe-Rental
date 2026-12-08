"""Property-based tests (F202) for pricing and availability, written with Hypothesis.

Example tests (test_pricing, test_availability) pin known answers. These state laws that must hold for any
input and let Hypothesis hunt for a counter-example: a longer rental never costs less, discounts never
exceed the base, totals add up, and the sweep line in `availability.peak_load` agrees with a brute-force
count. Runs are derandomized, so a CI failure reproduces locally with the printed example.
`pip install hypothesis` (CI installs it; the module skips itself when it is missing).
"""

import unittest
from datetime import datetime, timedelta

from frappe.tests.utils import FrappeTestCase

try:
	from hypothesis import HealthCheck, given, settings
	from hypothesis import strategies as st
except ImportError:  # pragma: no cover - only without the test dependency
	raise unittest.SkipTest("hypothesis is not installed") from None

from frappe_rental.services.core import availability, pricing

PROFILE = settings(max_examples=120, deadline=None, derandomize=True, suppress_health_check=list(HealthCheck))

START = datetime(2026, 3, 2, 9, 0)
UNITS = ("Minute", "Hour", "Day", "Week", "Month")
MODES = ("Per started unit", "Pro-rata", "Minimum charge")
minutes = st.integers(min_value=1, max_value=60 * 24 * 400)
rates = st.decimals(min_value="0.01", max_value="5000", places=2).map(float)
percents = st.integers(min_value=0, max_value=100)


def card(unit, rate, mode="Per started unit", minimum=0):
	return {
		"currency": "USD",
		"rounding_mode": mode,
		"minimum_charge": minimum,
		"rates": [{"idx": 1, "time_unit": unit, "rate": rate}],
	}


def request(minutes_long, **extra):
	return {
		"from_datetime": START,
		"to_datetime": START + timedelta(minutes=minutes_long),
		"timezone": "UTC",
		**extra,
	}


class TestPricingProperties(FrappeTestCase):
	@PROFILE
	@given(unit=st.sampled_from(UNITS), rate=rates, short=minutes, extra=minutes)
	def test_a_longer_rental_never_costs_less(self, unit, rate, short, extra):
		c = card(unit, rate)
		a = pricing.quote(request(short), c)["grand_total"]
		b = pricing.quote(request(short + extra), c)["grand_total"]
		self.assertGreaterEqual(b, a)

	@PROFILE
	@given(unit=st.sampled_from(UNITS), rate=rates, length=minutes, qty=st.integers(1, 20))
	def test_quantity_scales_the_base(self, unit, rate, length, qty):
		c = card(unit, rate)
		one = pricing.quote(request(length), c)["base_amount"]
		many = pricing.quote(request(length, qty=qty), c)["base_amount"]
		self.assertAlmostEqual(many, one * qty, delta=0.01 * qty)

	@PROFILE
	@given(
		unit=st.sampled_from(UNITS),
		rate=rates,
		length=minutes,
		group=percents,
		coupon=percents,
		tax=st.integers(0, 30),
		mode=st.sampled_from(MODES),
	)
	def test_totals_add_up_and_never_go_negative(self, unit, rate, length, group, coupon, tax, mode):
		q = pricing.quote(
			request(length, group_discount_pct=group, coupon_discount_pct=coupon, tax_rate=tax),
			card(unit, rate, mode, minimum=10),
		)
		self.assertGreaterEqual(q["discount_amount"], 0)
		self.assertLessEqual(q["discount_amount"], q["base_amount"] + 0.01)
		self.assertGreaterEqual(q["net_total"], -0.01)
		self.assertAlmostEqual(q["grand_total"], q["net_total"] + q["tax_amount"], delta=0.011)

	@PROFILE
	@given(unit=st.sampled_from(UNITS), length=minutes)
	def test_started_units_never_undercut_pro_rata(self, unit, length):
		started = pricing.billable_units(
			unit, START, START + timedelta(minutes=length), {}, "Per started unit"
		)
		pro_rata = pricing.billable_units(unit, START, START + timedelta(minutes=length), {}, "Pro-rata")
		self.assertGreaterEqual(started, pro_rata - 1e-6)
		self.assertEqual(started, int(started))
		self.assertGreaterEqual(started, 1)

	@PROFILE
	@given(unit=st.sampled_from(UNITS), rate=rates, length=minutes, minimum=st.integers(0, 3000))
	def test_minimum_charge_is_a_floor(self, unit, rate, length, minimum):
		q = pricing.quote(request(length), card(unit, rate, "Minimum charge", minimum))
		self.assertGreaterEqual(q["base_amount"], minimum - 0.01)

	@PROFILE
	@given(unit=st.sampled_from(UNITS), rate=rates, length=minutes)
	def test_quotes_are_deterministic_and_do_not_mutate_input(self, unit, rate, length):
		c, r = card(unit, rate), request(length)
		before = (repr(c), repr(r))
		self.assertEqual(pricing.quote(r, c), pricing.quote(r, c))
		self.assertEqual(before, (repr(c), repr(r)))

	@PROFILE
	@given(unit=st.sampled_from(UNITS), rate=rates, length=minutes, low=percents, high=percents)
	def test_a_bigger_discount_never_costs_more(self, unit, rate, length, low, high):
		low, high = sorted((low, high))
		c = card(unit, rate)
		a = pricing.quote(request(length, group_discount_pct=low), c)["grand_total"]
		b = pricing.quote(request(length, group_discount_pct=high), c)["grand_total"]
		self.assertLessEqual(b, a + 0.01)


windows = st.tuples(st.integers(0, 200), st.integers(1, 80)).map(lambda t: (t[0], t[0] + t[1]))
bookings = st.lists(st.tuples(windows, st.integers(1, 5)), max_size=12)


def at(hour):
	return START + timedelta(hours=hour)


class TestAvailabilityProperties(FrappeTestCase):
	@PROFILE
	@given(rows=bookings, query=windows)
	def test_peak_load_matches_a_brute_force_count(self, rows, query):
		data = [{"busy_from": at(a), "busy_to": at(b), "qty": q} for (a, b), q in rows]
		lo, hi = query
		got = availability.peak_load(data, at(lo), at(hi))
		# Hour grid: the load can only change on whole hours, so sampling every hour is exact.
		expected = 0
		for h in range(lo, hi):
			expected = max(expected, sum(q for (a, b), q in rows if a <= h < b))
		self.assertEqual(got, expected)

	@PROFILE
	@given(rows=bookings, query=windows, extra=st.tuples(windows, st.integers(1, 5)))
	def test_more_bookings_never_lower_the_peak(self, rows, query, extra):
		def peak(items):
			data = [{"busy_from": at(a), "busy_to": at(b), "qty": q} for (a, b), q in items]
			return availability.peak_load(data, at(query[0]), at(query[1]))

		self.assertGreaterEqual(peak([*rows, extra]), peak(rows))

	@PROFILE
	@given(rows=bookings, query=windows)
	def test_peak_is_bounded_by_total_quantity_and_order_free(self, rows, query):
		data = [{"busy_from": at(a), "busy_to": at(b), "qty": q} for (a, b), q in rows]
		peak = availability.peak_load(data, at(query[0]), at(query[1]))
		self.assertLessEqual(peak, sum(q for _w, q in rows))
		self.assertEqual(peak, availability.peak_load(list(reversed(data)), at(query[0]), at(query[1])))

	@PROFILE
	@given(a=windows, b=windows)
	def test_back_to_back_bookings_do_not_collide(self, a, b):
		"""A booking that ends exactly when another starts frees the unit for it (half-open windows)."""
		end = max(a[1], b[1])
		first = {"busy_from": at(a[0]), "busy_to": at(a[1]), "qty": 1}
		second = {"busy_from": at(a[1]), "busy_to": at(end + 1), "qty": 1}
		self.assertEqual(availability.peak_load([first, second], at(a[0]), at(end + 1)), 1)
