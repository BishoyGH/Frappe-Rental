"""Performance budget check for CI (F185).

``ci/perf-budget.json`` holds the data size and the p95 limits in milliseconds. ``run`` seeds that many busy
rows (``perf.load``), measures the hot paths and raises when any p95 is over its limit, so the CI job fails
with the numbers in the message:

    bench --site test.localhost execute frappe_rental.perf.budget.run

Run it on a throwaway site: the load run writes rows and rolls back at the end. Limits are set with generous
headroom over a quiet CI runner; tighten them when the numbers in the weekly runs stay far below.
"""

import json
import pathlib

import frappe

from frappe_rental.perf import load

BUDGET_FILE = pathlib.Path(__file__).resolve().parents[2] / "ci" / "perf-budget.json"


def read_budget(path: pathlib.Path = BUDGET_FILE) -> dict:
	return json.loads(path.read_text())


def violations(result: dict, limits: dict) -> list[str]:
	"""One line per measured path whose p95 is over its limit, and per limit with no measurement."""
	out = []
	for key, limit in limits.items():
		measured = result.get(key.removesuffix("_p95_ms") + "_ms")
		if not isinstance(measured, dict):
			out.append(f"{key}: no measurement")
		elif measured["p95"] > limit:
			out.append(f"{key}: p95 {measured['p95']} ms is over the {limit} ms budget")
	return out


def run(path: str | None = None) -> dict:
	budget = read_budget(pathlib.Path(path) if path else BUDGET_FILE)
	result = load.run(bookings=budget["bookings"], units=budget["units"], samples=budget["samples"])
	problems = violations(result, budget["limits"])
	print(json.dumps({"result": result, "problems": problems}, indent=2))
	if problems:
		frappe.throw("Performance budget exceeded:\n" + "\n".join(problems))
	return result
