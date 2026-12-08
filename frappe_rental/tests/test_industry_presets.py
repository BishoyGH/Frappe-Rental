"""Industry presets: the catalogue is consistent and every preset installs cleanly."""

import json
from pathlib import Path
from types import SimpleNamespace

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.rental.presets import industries as data
from frappe_rental.services.core import handover
from frappe_rental.services.setup import industry_presets as svc

TYPE_JSON = Path(
	frappe.get_app_path("frappe_rental", "rental_setup", "doctype", "rental_type", "rental_type.json")
)


def _options(fieldname):
	meta = json.loads(TYPE_JSON.read_text())
	return next(f["options"] for f in meta["fields"] if f["fieldname"] == fieldname).split("\n")


class TestCatalogue(FrappeTestCase):
	"""Pure data checks, no site writes."""

	def test_at_least_100_industries_with_unique_names(self):
		names = [row[0] for row in data.INDUSTRIES]
		self.assertGreaterEqual(len(names), 100)
		self.assertEqual(len(names), len(set(names)))
		self.assertEqual(len({svc.key_for(n) for n in names}), len(names))

	def test_spans_many_categories(self):
		self.assertGreaterEqual(len(svc.categories()), 12)

	def test_every_row_resolves(self):
		for preset in svc.all_presets():
			t = preset["type"]
			self.assertIn(t["time_unit"], _options("time_unit"), preset["name"])
			self.assertIn(t["mode"], _options("mode"), preset["name"])
			self.assertIn(t["identification_mode"], _options("identification_mode"), preset["name"])
			self.assertIn(t.get("meter_unit", ""), _options("meter_unit"), preset["name"])
			for clause in preset["clauses"]:
				self.assertIn(clause, data.CLAUSES, preset["name"])
			for check in t["handover_checklist"]:
				self.assertIn(check["applies_to"], ("Both", "Check-out", "Return"))
			for field in t["custom_fields"]:
				self.assertRegex(field["fieldname"], svc_fieldname_re())

	def test_field_vocabulary_is_consistent_with_core_presets(self):
		core = json.loads(
			Path(frappe.get_app_path("frappe_rental", "rental", "presets", "types.json")).read_text()
		)
		for preset in core:
			for f in preset["custom_fields"]:
				if f["applies_to"] == "Rental Item" and f["fieldname"] in data.FIELDS:
					label, fieldtype, options = data.FIELDS[f["fieldname"]]
					self.assertEqual(fieldtype, f["fieldtype"], f["fieldname"])
					self.assertEqual(options, f.get("options"), f["fieldname"])

	def test_deposit_flag_follows_percent(self):
		for preset in svc.all_presets():
			self.assertEqual(bool(preset["deposit_percent"]), bool(preset["type"]["requires_deposit"]))

	def test_unknown_key_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			svc.resolve(["no_such_industry"])

	def test_seed_checklist_filters_by_direction(self):
		svc.install(["car_rental"])
		booking = SimpleNamespace(rental_type="Car Rental")
		out = SimpleNamespace(handover_type="Check-out", rows=[])
		out.append = lambda _t, row: out.rows.append(row["check"])
		handover.seed_checklist(out, booking)
		self.assertIn("Driving licence verified", out.rows)
		back = SimpleNamespace(handover_type="Return", rows=[])
		back.append = lambda _t, row: back.rows.append(row["check"])
		handover.seed_checklist(back, booking)
		self.assertNotIn("Driving licence verified", back.rows)
		self.assertIn("Odometer and fuel level recorded", back.rows)


def svc_fieldname_re():
	from frappe_rental.services.core.rental_type import FIELDNAME_RE

	return FIELDNAME_RE


class TestInstall(FrappeTestCase):
	def test_every_industry_installs_and_is_idempotent(self):
		created = svc.install()
		self.assertTrue(set(created) <= {r[0] for r in data.INDUSTRIES})
		for name, _c, _a, _f, _o in data.INDUSTRIES:
			self.assertTrue(frappe.db.exists("Rental Type", name), name)
		self.assertEqual(svc.install(), [])

	def test_installed_type_has_checklist_terms_deposit_and_fields(self):
		svc.install(["camera_rental"])
		doc = frappe.get_doc("Rental Type", "Camera Rental")
		self.assertEqual(doc.industry, "camera_rental")
		self.assertTrue(doc.handover_checklist)
		self.assertEqual(json.loads(doc.terminology)["unit"], "Camera")
		self.assertTrue(doc.requires_deposit and doc.deposit_rule)
		self.assertTrue(frappe.db.exists("Rental Terms Template", {"rental_type": "Camera Rental"}))
		self.assertTrue(frappe.db.exists("Custom Field", {"dt": "Rental Item", "fieldname": "lens_mount"}))

	def test_existing_type_is_not_overwritten(self):
		svc.install(["boat_rental"])
		frappe.db.set_value("Rental Type", "Boat Rental", "min_duration", 3)
		svc.install(["boat_rental"])
		self.assertEqual(frappe.db.get_value("Rental Type", "Boat Rental", "min_duration"), 3)

	def test_catalogue_marks_installed_and_filters(self):
		svc.install(["hostel_bed"])
		rows = svc.catalogue(search="hostel")
		self.assertEqual([r["name"] for r in rows], ["Hostel Bed"])
		self.assertTrue(rows[0]["installed"])
		self.assertTrue(all(r["category"] == "Medical" for r in svc.catalogue(category="Medical")))
