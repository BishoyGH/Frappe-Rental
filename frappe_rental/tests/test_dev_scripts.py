"""The bundle budget check (F190) and the flaky-test ledger (F209). Plain unittest: no site needed."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def load(name):
	spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


class TestBundleBudget(unittest.TestCase):
	def test_classify_and_check(self):
		bb = load("bundle_budget")
		self.assertEqual(bb.classify("index-AbC123.js"), "entry_gzip_kb")
		self.assertEqual(
			bb.classify("Button.vue_vue_type_script_setup_true_lang-x.js"), "shared_chunk_gzip_kb"
		)
		self.assertEqual(bb.classify("BookingDetail-x.js"), "page_chunk_gzip_kb")
		budget = {"entry_gzip_kb": 90, "page_chunk_gzip_kb": 15, "shared_chunk_gzip_kb": 70}
		rows = [("index-a.js", "entry_gzip_kb", 80.0), ("Big-a.js", "page_chunk_gzip_kb", 16.0)]
		problems = bb.check(rows, budget)
		self.assertEqual(len(problems), 1)
		self.assertIn("Big-a.js", problems[0])

	def test_measure_gzips_files(self):
		bb = load("bundle_budget")
		with tempfile.TemporaryDirectory() as d:
			(Path(d) / "index-a.js").write_text("x" * 100000)
			rows = bb.measure(Path(d))
		self.assertEqual(len(rows), 1)
		self.assertLess(rows[0][2], 5)  # repeats compress well


class TestFlakyTracker(unittest.TestCase):
	LOG = (
		"FAIL: test_alpha (frappe_rental.tests.test_x.TestX.test_alpha)\n"
		"ERROR: test_beta (frappe_rental.tests.test_y.TestY.test_beta)\n"
		"  ✘  3 [chromium] › settings.spec.js:12:1 › alert rules show the defaults (4.2s)\n"
		"FAILED tests/test_z.py::test_gamma\n"
		"ok: test_fine\n"
	)

	def test_parse_all_three_shapes(self):
		ft = load("flaky_tracker")
		found = ft.parse_failures(self.LOG + self.LOG)
		self.assertEqual(len(found), 4)
		self.assertIn("frappe_rental.tests.test_x.TestX.test_alpha", found)
		self.assertIn("tests/test_z.py::test_gamma", found)

	def test_record_is_idempotent_and_report_counts(self):
		ft = load("flaky_tracker")
		with tempfile.TemporaryDirectory() as d:
			ledger = Path(d) / "FLAKY.md"
			self.assertEqual(len(ft.record("16", self.LOG, ledger, "2026-12-01")), 4)
			self.assertEqual(ft.record("16", self.LOG, ledger, "2026-12-01"), [])  # same day, same test
			ft.record(
				"15", "FAIL: test_alpha (frappe_rental.tests.test_x.TestX.test_alpha)", ledger, "2026-12-02"
			)
			top = ft.report(ledger)[0]
		self.assertEqual(top, ("frappe_rental.tests.test_x.TestX.test_alpha", 2))
		self.assertEqual(ft.record("16", "all good", ledger), [])
