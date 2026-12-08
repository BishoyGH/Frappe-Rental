"""Price rounding rules (F035)."""

from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core.rounding import round_amount


class TestRounding(FrappeTestCase):
	def test_rules(self):
		self.assertEqual(round_amount(12.34, None), 12.34)
		self.assertEqual(round_amount(12.34, "Nearest 1"), 12)
		self.assertEqual(round_amount(12.5, "Nearest 1"), 13)
		self.assertEqual(round_amount(122.4, "Nearest 5"), 120)
		self.assertEqual(round_amount(122.6, "Nearest 5"), 125)
		self.assertEqual(round_amount(96, "Nearest 10"), 100)
		self.assertEqual(round_amount(100, "Ends in .99"), 99.99)
		self.assertEqual(round_amount(0.3, "Ends in .99"), 0.99)
		self.assertEqual(round_amount(0, "Ends in .99"), 0)
		self.assertEqual(round_amount(50, "Unknown rule"), 50)

	def test_default_precision_is_two_decimals_and_can_be_changed(self):
		"""Found by mutation testing (F203): nothing pinned the default precision."""
		self.assertEqual(round_amount(10.126, None), 10.13)
		self.assertEqual(round_amount(10.126, None, 3), 10.126)
		self.assertEqual(round_amount(10.126, None, 0), 10)
