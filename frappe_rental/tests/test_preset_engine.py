"""Preset engine v2 (F263) and the Egypt variants (F268): language, preview, uninstall, update, samples."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.rental.presets import i18n
from frappe_rental.rental.presets import industries as data
from frappe_rental.services.setup import industry_presets as svc
from frappe_rental.services.setup import sample_data


class TestLanguageData(FrappeTestCase):
	def test_arabic_tables_cover_the_catalogue(self):
		ar = i18n.LANGUAGES["ar"]
		checks = {t for a in data.ARCHETYPES.values() for t, _w in a.get("checks", [])}
		checks |= {t for r in data.INDUSTRIES for t, _w in r[4].get("checks", [])}
		self.assertFalse(checks - set(ar["checks"]))
		self.assertFalse(set(data.FIELDS) - set(ar["fields"]))
		self.assertFalse(set(data.CLAUSES) - set(ar["clauses"]))
		self.assertFalse({r[1] for r in data.INDUSTRIES} - set(ar["categories"]))
		self.assertFalse({r[4].get("unit", "Item") for r in data.INDUSTRIES} - set(ar["units"]))
		self.assertFalse({r[4].get("customer", "Customer") for r in data.INDUSTRIES} - set(ar["customers"]))

	def test_egypt_niche_batches(self):
		"""F265 to F267: Egypt presets are data rows with Arabic names, valid keys and icons."""
		import re

		from frappe_rental.rental.presets import egypt, icons

		rows = egypt.rows(
			{egypt.key(r[0]) for r in data.INDUSTRIES if r[0] not in {x[0] for x in egypt.rows()}}
		)
		self.assertGreaterEqual(len(rows), 500)
		keys = [egypt.key(r[0]) for r in rows]
		self.assertEqual(len(keys), len(set(keys)))
		self.assertTrue(all(re.fullmatch(r"[a-z0-9_]+", k) for k in keys))
		over = i18n.PRESETS["ar"]
		self.assertFalse(set(keys) - set(over))
		self.assertTrue(all(over[k]["name"] and over[k]["unit"] for k in keys))
		self.assertEqual(sum(1 for r in rows if r[2] == "Community") >= 80, True)
		for category in egypt.CATEGORIES:
			self.assertIn(category, i18n.AR_CATEGORIES)
			self.assertNotEqual(icons.CATEGORY_ICONS[category], "package")

	def test_egypt_variants_point_at_real_presets(self):
		keys = {svc.key_for(r[0]) for r in data.INDUSTRIES}
		over = i18n.PRESETS["ar"]
		self.assertGreaterEqual(len(over), 20)
		self.assertFalse(set(over) - keys)

	def test_localized_swaps_words_and_keeps_english_for_gaps(self):
		base = next(p for p in svc.all_presets() if p["key"] == "car_rental")
		ar = svc.localized(base, "ar")
		self.assertEqual(ar["name"], "إيجار سيارات")
		self.assertEqual(ar["deposit_percent"], 25)
		self.assertEqual(json.loads(ar["type"]["terminology"])["unit"], "سيارة")
		self.assertEqual(ar["type"]["category"], "Vehicles")  # the stored category stays the stable key
		self.assertEqual(ar["label"], "السيارات والمركبات")
		self.assertTrue(any("المخالفات" in c["title"] for c in ar["clause_rows"]))
		self.assertEqual(svc.localized(base, "xx")["name"], "Car Rental")
		self.assertEqual(svc.language("ar-EG"), "ar")
		self.assertEqual(svc.language("fr"), "en")
		# an untranslated preset still gets Arabic words from the tables
		other = svc.localized(next(p for p in svc.all_presets() if p["key"] == "crane_hire"), "ar")
		self.assertEqual(other["name"], "Crane Hire")
		self.assertEqual(json.loads(other["type"]["terminology"])["unit"], "ونش")


class TestEngine(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_setup_complete()

	def setUp(self):
		# custom-field installs commit, so a rollback cannot isolate these tests: clean up explicitly
		self._clean()
		self.addCleanup(self._clean)

	@staticmethod
	def _clean():
		sample_data.clear()
		svc.uninstall()
		# commit: installing commits (custom fields are DDL), so an uncommitted delete would be rolled back at the
		# end of the class and leave a type without its terms template behind for other tests
		frappe.db.commit()  # nosemgrep

	def test_groups_and_catalogue_follow_language(self):
		groups = svc.groups("ar")
		self.assertEqual({g["category"] for g in groups}, set(svc.categories()))
		self.assertTrue(all(g["icon"] and g["count"] for g in groups))
		rows = svc.catalogue(category="Vehicles", search="سيارات", lang="ar")
		self.assertIn("إيجار سيارات", [r["name"] for r in rows])
		self.assertEqual(
			svc.catalogue(search="Car Rental", lang="ar")[0]["key"], "car_rental"
		)  # English still finds it

	def test_preview_writes_nothing_and_flags_installed(self):
		before = frappe.db.count("Rental Type")
		out = svc.preview(["wedding_venue", "boat_rental"], lang="ar")
		self.assertEqual(frappe.db.count("Rental Type"), before)
		self.assertEqual(out["totals"]["types"] + out["totals"]["skipped"], 2)
		venue = next(p for p in out["presets"] if p["key"] == "wedding_venue")
		self.assertEqual(venue["name"], "قاعة أفراح")
		self.assertTrue(venue["clauses"] and venue["fields"] and venue["blurb"])
		svc.install(["boat_rental"], lang="ar")
		again = svc.preview(["boat_rental"], lang="ar")
		self.assertEqual(again["presets"][0]["status"], "installed")
		self.assertEqual(again["totals"]["types"], 0)

	def test_arabic_install_is_idempotent_and_matched_by_key(self):
		created = svc.install(["wedding_venue"], lang="ar")
		self.assertEqual(created, ["قاعة أفراح"])
		doc = frappe.get_doc("Rental Type", "قاعة أفراح")
		self.assertEqual(doc.industry, "wedding_venue")
		self.assertEqual(json.loads(doc.terminology)["customer"], "العروسان")
		self.assertEqual(doc.deposit_rule, "عربون 30%")
		self.assertTrue(frappe.db.exists("Rental Terms Template", {"rental_type": "قاعة أفراح"}))
		self.assertEqual(svc.install(["wedding_venue"], lang="ar"), [])
		self.assertEqual(
			svc.install(["wedding_venue"], lang="en"), []
		)  # same preset, other language: not a duplicate
		self.assertFalse(frappe.db.exists("Rental Type", "Wedding Venue"))
		self.assertTrue(
			next(r for r in svc.catalogue(search="wedding venue") if r["key"] == "wedding_venue")["installed"]
		)

	def test_install_one_group_only(self):
		created = svc.install(category="Fashion", lang="ar")
		self.assertTrue(created)
		self.assertFalse(frappe.db.exists("Rental Type", {"industry": "car_rental"}))
		self.assertEqual(svc.install(category="Fashion", lang="ar"), [])

	def test_uninstall_removes_unused_keeps_used(self):
		svc.install(["camera_rental", "boat_rental"])
		frappe.get_doc(
			{"doctype": "Rental Item", "item_name": "Sample uninstall cam", "rental_type": "Camera Rental"}
		).insert()
		out = svc.uninstall(["camera_rental", "boat_rental"])
		self.assertEqual(out["removed"], ["Boat Rental"])
		self.assertEqual([k["name"] for k in out["kept"]], ["Camera Rental"])
		self.assertFalse(frappe.db.exists("Rental Type", "Boat Rental"))
		self.assertFalse(frappe.db.exists("Rental Terms Template", {"rental_type": "Boat Rental"}))
		self.assertEqual(svc.uninstall(["boat_rental"]), {"removed": [], "kept": []})  # twice is harmless
		sample_data.clear()
		self.assertEqual(svc.uninstall(["camera_rental"])["removed"], ["Camera Rental"])

	def test_update_adds_missing_and_keeps_edits(self):
		svc.install(["camera_rental"])
		doc = frappe.get_doc("Rental Type", "Camera Rental")
		doc.min_duration = 5
		gone = doc.handover_checklist[0].check
		doc.handover_checklist = doc.handover_checklist[1:]
		doc.save()
		template = frappe.get_doc("Rental Terms Template", {"rental_type": "Camera Rental"})
		dropped = template.clauses[0].clause
		template.clauses = template.clauses[1:]
		template.save()
		out = svc.update(["camera_rental"])
		self.assertIn(gone, out["Camera Rental"])
		self.assertEqual(frappe.db.get_value("Rental Clause", dropped, "title") in out["Camera Rental"], True)
		self.assertEqual(frappe.db.get_value("Rental Type", "Camera Rental", "min_duration"), 5)
		self.assertEqual(svc.update(["camera_rental"]), {})  # nothing left to add

	def test_update_in_arabic_does_not_duplicate_english_lines(self):
		svc.install(["camera_rental"])
		self.assertEqual(svc.update(["camera_rental"], lang="ar"), {})

	def test_sample_prices_make_one_sample_item_that_clear_removes(self):
		svc.install(["wedding_venue"], lang="ar", sample_prices=True)
		item = frappe.db.get_value("Rental Item", {"item_name": "نموذج قاعة أفراح"})
		self.assertTrue(item)
		rate = frappe.db.get_value(
			"Rental Rate", {"parent": frappe.db.get_value("Rental Item", item, "rate_card")}, "rate"
		)
		self.assertGreater(rate, 0)
		self.assertIn(item, sample_data._items())
		self.assertEqual(svc.install(["wedding_venue"], lang="ar", sample_prices=True), [])
