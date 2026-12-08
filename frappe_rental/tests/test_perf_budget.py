"""Performance budget logic and a tiny load run (F185). The real thresholds run in .github/workflows/perf.yml."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.perf import budget, load
from frappe_rental.services.setup.setup import create_defaults


class TestPerfBudget(FrappeTestCase):
	def test_budget_file_is_complete(self):
		data = budget.read_budget()
		self.assertTrue({"bookings", "units", "samples", "limits"} <= set(data))
		for key, limit in data["limits"].items():
			self.assertTrue(key.endswith("_p95_ms"), key)
			self.assertGreater(limit, 0)

	def test_violations_name_the_slow_path(self):
		result = {"search_ms": {"p50": 10, "p95": 900}, "is_available_ms": {"p50": 1, "p95": 2}}
		limits = {"search_p95_ms": 500, "is_available_p95_ms": 50, "missing_p95_ms": 1}
		out = budget.violations(result, limits)
		self.assertEqual(len(out), 2)
		self.assertIn("search_p95_ms: p95 900 ms is over the 500 ms budget", out)
		self.assertIn("missing_p95_ms: no measurement", out)
		self.assertEqual(budget.violations(result, {"search_p95_ms": 1000}), [])

	def test_small_load_run_measures_every_budgeted_path(self):
		company = ensure_setup_complete()
		create_defaults()
		cur = frappe.db.get_value("Company", company, "default_currency")
		if not frappe.db.exists("Rental Rate Card", "T185 Card"):
			frappe.get_doc(
				{
					"doctype": "Rental Rate Card",
					"card_name": "T185 Card",
					"currency": cur,
					"rates": [{"time_unit": "Hour", "rate": 10}],
				}
			).insert()
		if not frappe.db.exists("Rental Type", "T185 Type"):
			frappe.get_doc(
				{"doctype": "Rental Type", "type_name": "T185 Type", "mode": "Resource", "time_unit": "Hour"}
			).insert()
		result = load.run(bookings=200, units=5, samples=10, rental_type="T185 Type")
		limits = budget.read_budget()["limits"]
		self.assertEqual([p for p in budget.violations(result, limits) if "no measurement" in p], [])
