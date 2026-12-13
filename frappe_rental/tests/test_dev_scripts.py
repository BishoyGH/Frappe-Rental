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


class TestMutationCheck(unittest.TestCase):
	SOURCE = "def over(a, b):\n\tif a > b and b != 0:\n\t\treturn a - b * 2\n\treturn not a\n"

	def test_every_site_gives_a_different_valid_program(self):
		import ast

		mc = load("mutation_check")
		found = mc.sites(ast.parse(self.SOURCE))
		self.assertEqual(
			sorted({kind for kind, _l, _i in found}), ["binary", "bool", "compare", "constant", "not"]
		)
		baseline = ast.unparse(ast.parse(self.SOURCE))
		for site in found:
			mutant = mc.mutate(self.SOURCE, site)
			ast.parse(mutant)
			self.assertNotEqual(mutant, baseline, site)

	def test_runner_decides_killed_or_survived_and_the_file_is_restored(self):
		mc = load("mutation_check")
		with tempfile.TemporaryDirectory() as tmp:
			target = Path(tmp) / "svc.py"
			target.write_text(self.SOURCE)
			self.assertEqual(
				mc.main(["--target", str(target), "--runner", "true", "--limit", "50", "--min-score", "1"]), 1
			)
			cmp = f"cmp -s {target} {target}.orig"
			self.assertEqual(
				mc.main(["--target", str(target), "--runner", cmp, "--limit", "3"]), 2
			)  # red baseline
			Path(f"{target}.orig").write_text(self.SOURCE)
			# Any change to the file makes this "test suite" fail, so every mutant is killed.
			self.assertEqual(
				mc.main(["--target", str(target), "--runner", cmp, "--limit", "50", "--min-score", "100"]), 0
			)
			self.assertEqual(target.read_text(), self.SOURCE)
			self.assertEqual(mc.main(["--target", str(target), "--list", "--limit", "3"]), 0)


class TestDevContainerEnv(unittest.TestCase):
	def test_env_file_comes_from_versions_yml_for_both_majors(self):
		import yaml

		env = load("devcontainer_env")
		data = yaml.safe_load((SCRIPTS.parent / "ci" / "versions.yml").read_text())["versions"]
		for major in ("15", "16"):
			text = env.render(major)
			self.assertIn(f"MARIADB_IMAGE={data[major]['mariadb_image']}\n", text)
			self.assertIn(f"REDIS_VERSION={data[major]['redis']}\n", text)

	def test_compose_file_hard_codes_no_versions(self):
		compose = (SCRIPTS.parent / ".devcontainer" / "docker-compose.yml").read_text()
		self.assertIn("${MARIADB_IMAGE}", compose)
		self.assertNotRegex(compose, r"mariadb:\d")


class TestA11yLint(unittest.TestCase):
	def test_flags_the_usual_mistakes_and_passes_good_markup(self):
		lint = load("a11y_lint")
		bad = """<template><div>
<img src="a.png">
<button><svg /></button>
<Button :tooltip="'x'"><Icon /></Button>
<div @click="go">row</div>
<input type="text">
<FormControl v-model="a" type="select" />
<a>no target</a>
<span tabindex="3">x</span>
<input aria-label="ok" autofocus>
</div></template>"""
		rules = sorted(f.split(" ")[1] for f in lint.lint_text(bad, "x.vue"))
		self.assertEqual(
			rules,
			[
				"autofocus",
				"button-name",
				"button-name",
				"click-keyboard",
				"img-alt",
				"input-label",
				"input-label",
				"link-target",
				"tabindex-positive",
			],
		)
		good = """<template><div>
<img src="a.png" alt="logo"><button>Save</button><Button :label="x" /><Button><span class="sr-only">Go</span><I /></Button>
<div role="button" tabindex="0" @click="go">row</div><td @click.stop>cell</td>
<label>Name <input type="text"></label><input aria-label="Search"><FormControl :label="a" />
<FormControl placeholder="Search" type="text" /><a href="/x">x</a>
</div></template>"""
		self.assertEqual(lint.lint_text(good, "y.vue"), [])

	def test_app_has_no_new_findings(self):
		lint = load("a11y_lint")
		if not lint.SRC.exists():  # an installed copy has no frontend sources
			self.skipTest("frontend sources not present")
		self.assertEqual(lint.main([]), 0)


class TestWalkthroughScripts(unittest.TestCase):
	def test_script_has_a_row_per_scene_with_timings(self):
		wt = load("walkthrough_scripts")
		data = {
			"id": "demo",
			"title": "Demo",
			"steps": [
				{"image": "01.png", "show": "Page", "say": "One two three four five six seven."},
				{"image": "02.png", "show": "Next", "say": "Done."},
			],
		}
		text = wt.render(data)
		self.assertIn('title: "Video: Demo"', text)
		self.assertIn("![Page](/Frappe-Rental/walkthrough-img/demo-01.png)", text)
		self.assertEqual(text.count("\n| "), 4)  # header, divider and two scenes
		self.assertEqual(wt.seconds("Done."), 2)  # one word plus the pause, rounded
		self.assertGreater(wt.seconds("word " * 70), wt.seconds("word " * 7))
