"""Fuzzy search index (F184): typos, Arabic spellings, permissions, rebuild rules."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import fuzzy_index, global_search
from frappe_rental.services.setup.setup import create_defaults

FIELDS = ("name", "customer_name")


def customer(name: str) -> str:
	doc = frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": "Individual"})
	doc.insert(ignore_permissions=True)  # test fixture
	return doc.name


class TestFuzzyIndex(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_setup_complete()
		create_defaults()
		tag = random_string(4).lower()
		cls.tag = tag
		cls.toyota = customer(f"Toyota Corolla {tag}")
		cls.ahmad = customer(f"أحمد محمود {tag}")
		cls.other = customer(f"Zebra Holdings {tag}")

	def setUp(self):
		frappe.set_user("Administrator")
		fuzzy_index.reset()

	def test_normalise_merges_arabic_variants_and_accents(self):
		self.assertEqual(fuzzy_index.normalise("أحمد"), fuzzy_index.normalise("احمد"))
		self.assertEqual(fuzzy_index.normalise("مَدْرَسَة"), fuzzy_index.normalise("مدرسه"))
		self.assertEqual(fuzzy_index.normalise("Café—Müller"), "cafe muller")

	def test_typos_find_the_customer(self):
		for typed in (f"toyta corola {self.tag}", f"tyota {self.tag}", "corrola"):
			names = fuzzy_index.match("Customer", FIELDS, typed)
			self.assertIn(self.toyota, names, typed)
		self.assertNotIn(self.other, fuzzy_index.match("Customer", FIELDS, "toyta corola"))

	def test_arabic_spelling_variants_match(self):
		self.assertIn(self.ahmad, fuzzy_index.match("Customer", FIELDS, f"احمد {self.tag}"))

	def test_short_or_unrelated_queries_find_nothing(self):
		self.assertEqual(fuzzy_index.match("Customer", FIELDS, "to"), [])
		self.assertEqual(fuzzy_index.match("Customer", FIELDS, "qqqxxzzy"), [])

	def test_exact_results_come_first_and_fuzzy_ones_are_marked(self):
		rows = global_search.search(f"Toyta {self.tag}", 5)
		hit = next(r for r in rows if r["name"] == self.toyota)
		self.assertTrue(hit["fuzzy"])
		exact = global_search.search(f"Toyota Corolla {self.tag}", 5)
		self.assertNotIn("fuzzy", next(r for r in exact if r["name"] == self.toyota))

	def test_results_respect_the_users_permissions(self):
		email = "t-fuzzy-nobody@example.com"
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{"doctype": "User", "email": email, "first_name": "No", "send_welcome_email": 0}
			).insert(ignore_permissions=True)  # test fixture
		fuzzy_index.match("Customer", FIELDS, "toyta")  # index built as admin
		frappe.set_user(email)
		try:
			self.assertEqual(
				[r for r in global_search.search("toyta corola", 5) if r["doctype"] == "Customer"], []
			)
		finally:
			frappe.set_user("Administrator")

	def test_new_records_appear_after_the_rebuild_window(self):
		fuzzy_index.match("Customer", FIELDS, "quokka")
		late = customer(f"Quokka Ltd {self.tag}")
		with patch.object(fuzzy_index, "MIN_REBUILD", 10**6):
			self.assertNotIn(late, fuzzy_index.match("Customer", FIELDS, "quokka"))  # stale but fast
		with patch.object(fuzzy_index, "MIN_REBUILD", 0):
			self.assertIn(late, fuzzy_index.match("Customer", FIELDS, "quoka"))
		frappe.delete_doc("Customer", late, force=True, ignore_permissions=True)  # test cleanup

	def test_saving_a_customer_bumps_the_generation(self):
		before = fuzzy_index.generation()
		frappe.get_doc("Customer", self.other).save(ignore_permissions=True)  # test fixture
		self.assertGreater(fuzzy_index.generation(), before)
