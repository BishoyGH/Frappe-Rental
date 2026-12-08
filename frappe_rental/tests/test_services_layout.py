"""Layout of `services/` (A023-A026): subpackages, shared helpers and the preset data files."""

import pathlib

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.rental.presets import egypt, industries
from frappe_rental.rental.presets.loader import DATA, load_json, tuplify
from frappe_rental.services import _common

SERVICES = pathlib.Path(__file__).resolve().parents[1] / "services"


class TestServicesLayout(FrappeTestCase):
	def test_every_service_lives_in_a_subpackage(self):
		loose = [p.name for p in SERVICES.glob("*.py") if p.name not in ("__init__.py", "_common.py")]
		self.assertEqual(loose, [])
		for pkg in (p for p in SERVICES.iterdir() if p.is_dir() and p.name != "__pycache__"):
			self.assertTrue((pkg / "__init__.py").exists(), pkg.name)

	def test_day_bounds(self):
		self.assertEqual(_common.day_bounds("2026-03-04"), ("2026-03-04 00:00:00", "2026-03-04 23:59:59"))

	def test_require_any_role(self):
		_common.require_any_role(["System Manager"])
		with self.assertRaises(frappe.PermissionError):
			_common.require_any_role(["No Such Role"])

	def test_preset_data_files_load_with_tuples(self):
		self.assertTrue((DATA / "industries.json").exists())
		self.assertIsInstance(industries.INDUSTRIES[0], tuple)
		self.assertIsInstance(industries.INDUSTRIES[0][3], list)
		self.assertGreater(len(industries.INDUSTRIES), 600)
		self.assertTrue(egypt.rows())

	def test_tuplify_keeps_listed_keys_as_lists(self):
		self.assertEqual(tuplify({"a": [1, [2]], "checks": [3]}), {"a": (1, (2,)), "checks": [3]})
		self.assertIn("GROUPS", load_json("report_packs"))
