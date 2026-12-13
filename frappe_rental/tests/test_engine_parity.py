"""R035: the ported pricing engine gives the same answers as the legacy engine (commit 359b77e).

`fixtures/engine_pricing.json` holds requests, cards and the totals the legacy engine produced for them.
`services/core/pricing.py` has not changed since that commit; the test keeps it that way.
"""

import json
from pathlib import Path

from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import pricing

FIXTURE = Path(__file__).parent / "fixtures" / "engine_pricing.json"


class TestEngineParity(FrappeTestCase):
	def test_pricing_matches_legacy(self):
		cases = json.loads(FIXTURE.read_text())
		self.assertGreaterEqual(len(cases), 9)
		for case in cases:
			with self.subTest(case["name"]):
				request = dict(case["request"])
				if "seasons" in request:
					request["seasons"] = {k: tuple(v) for k, v in request["seasons"].items()}
				result = pricing.quote(request, case["card"])
				self.assertEqual(json.loads(json.dumps(result, default=str)), case["expected"])
