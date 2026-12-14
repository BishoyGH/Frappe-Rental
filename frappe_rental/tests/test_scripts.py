"""Developer scripts: compat inventory."""

import importlib.util
import pathlib
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent.parent / "scripts"


def load(name):
	spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


@unittest.skipUnless(SCRIPTS.exists(), "scripts folder is not part of this install")
class TestScripts(unittest.TestCase):
	def test_compat_inventory_lists_modules(self):
		inv = load("compat_inventory")
		rows = inv.inventory()
		self.assertTrue(rows)
		self.assertTrue(all(r["has_docstring"] for r in rows))
		self.assertIn("| Module |", inv.render(rows))
