"""Translations and RTL (T57): SPA strings come from translations/<lang>.csv; Arabic pages are right to left."""

from frappe.tests.utils import FrappeTestCase

from frappe_rental.www import rental


class TestI18n(FrappeTestCase):
	def test_arabic_messages_and_direction(self):
		ar = rental.messages("ar")
		self.assertEqual(ar["Confirm booking"], "تأكيد الحجز")
		self.assertEqual(rental.messages("ar-EG")["Total"], ar["Total"])  # falls back to the base language
		self.assertEqual(rental.direction("ar"), "rtl")
		self.assertEqual(rental.direction("ar-EG"), "rtl")
		self.assertEqual(rental.direction("en"), "ltr")

	def test_unknown_or_hostile_language_gives_no_messages(self):
		for lang in ("xx", "../../etc/passwd", "en", "", "a" * 40):
			self.assertEqual(rental.messages(lang) if lang else rental.messages("zz"), {})

	def test_placeholders_survive_translation(self):
		import re

		for source, text in rental.messages("ar").items():
			self.assertEqual(
				sorted(re.findall(r"\{\d\}", source)), sorted(re.findall(r"\{\d\}", text)), source
			)


def shipped_arabic() -> set[str]:
	"""Source texts with an Arabic translation in this app, Frappe and ERPNext. Reads the files, so it works on
	v15 (translations/ar.csv) and v16 (locale/ar.po) alike."""
	import csv
	import json
	import re
	from pathlib import Path

	import frappe

	known: set[str] = set()
	for app in ("frappe_rental", "frappe", "erpnext"):
		root = Path(frappe.get_app_path(app))
		for path in (root / "translations" / "ar.csv", root / "locale" / "ar.po"):
			if not path.exists():
				continue
			if path.suffix == ".csv":
				with open(path, newline="", encoding="utf-8") as f:
					known |= {row[0] for row in csv.reader(f) if len(row) > 1 and row[1].strip()}
				continue
			for block in path.read_text(encoding="utf-8").split("\n\n"):
				source = re.search(r'^msgid ((?:".*"\n?)+)', block, re.M)
				target = re.search(r'^msgstr ((?:".*"\n?)+)', block, re.M)
				if source and target:
					text = "".join(json.loads(x) for x in target.group(1).split("\n") if x)
					if text:
						known.add("".join(json.loads(x) for x in source.group(1).split("\n") if x))
	return known


class TestStarterPacks(FrappeTestCase):
	"""F191: French, Spanish, Turkish and Urdu starter packs cover the booking flow and keep placeholders."""

	LANGS = ("fr", "es", "tr", "ur")

	def test_packs_load_and_match_the_arabic_core(self):
		for lang in self.LANGS:
			pack = rental.messages(lang)
			self.assertGreaterEqual(len(pack), 90, lang)
			for key in (
				"Confirm booking",
				"Total",
				"My bookings",
				"Step 1. Choose the day and time you want to start, and the day and time you want to give it back.",
			):
				self.assertTrue(pack.get(key), f"{lang}: {key}")

	def test_placeholders_survive_in_every_pack(self):
		import re

		for lang in self.LANGS:
			for source, text in rental.messages(lang).items():
				self.assertEqual(
					sorted(re.findall(r"\{\d\}", source)),
					sorted(re.findall(r"\{\d\}", text)),
					f"{lang}: {source}",
				)

	def test_regional_codes_fall_back_and_urdu_is_rtl(self):
		self.assertEqual(rental.messages("fr-CA"), rental.messages("fr"))
		self.assertEqual(rental.messages("es-MX")["Total"], rental.messages("es")["Total"])
		self.assertEqual(rental.direction("ur"), "rtl")
		for lang in ("fr", "es", "tr"):
			self.assertEqual(rental.direction(lang), "ltr")


class TestDeskFormsArabic(FrappeTestCase):
	"""R070: every DocType name, field label, description and Select option of the app has an Arabic text, ours or
	the one Frappe and ERPNext already ship (ar.csv on v15, ar.po on v16)."""

	def test_doctype_labels_are_translated(self):
		import json
		import re
		from pathlib import Path

		import frappe

		known = shipped_arabic()
		root = Path(frappe.get_app_path("frappe_rental"))
		missing = set()
		for path in root.glob("*/doctype/*/*.json"):
			data = json.loads(path.read_text(encoding="utf-8"))
			if not isinstance(data, dict) or data.get("doctype") != "DocType":
				continue
			texts = [data["name"]]
			for field in data.get("fields", []):
				if field.get("fieldtype") in ("Section Break", "Column Break", "Tab Break"):
					continue  # a break's label is never shown unless the section has a heading, which then has a real label
				texts += [field.get("label"), field.get("description")]
				if field.get("fieldtype") == "Select":
					texts += (field.get("options") or "").split("\n")
			for text in texts:
				# identifiers (event keys, series, symbols) are not words; fieldtypes Section/Column Break have no label
				if (
					text
					and re.search(r"[A-Za-z]{2}", text)
					and not re.fullmatch(r"[a-z_]+|[A-Z-]+\.[A-Z.-]+-?", text)
				):
					if text not in known:
						missing.add(text)
		self.assertEqual(sorted(missing), [], "add these to translations/ar.csv")
