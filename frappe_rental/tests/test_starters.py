import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.setup import starters

NICHES = {
	"hall": "Hall",
	"car": "Car",
	"tool-pool": "Tool Pool",
	"copier": "Copier Black and White",
	"guard-post": "Guard Post",
	"cleaning-site": "Cleaning Site",
}


class TestStarters(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def test_every_niche_creates_a_rental_type_with_no_code(self):
		listed = {s["name"] for s in starters.list_starters()}
		self.assertTrue(set(NICHES) <= listed)
		self.assertNotIn("demo", listed)
		for starter, type_name in NICHES.items():
			frappe.db.delete("Rental Type", {"type_name": ["like", f"{type_name.split()[0]}%"]})
			created = starters.import_starter(starter)
			self.assertIn(type_name, created)
			self.assertTrue(frappe.db.exists("Rental Type", type_name))
			self.assertEqual(starters.import_starter(starter), [])  # idempotent

	def test_copier_has_one_meter_per_kind(self):
		starters.import_starter("copier")
		kinds = {
			frappe.db.get_value("Rental Type", n, "meter_kind")
			for n in ("Copier Black and White", "Copier Colour")
		}
		self.assertEqual(kinds, {"Black and White", "Colour"})

	def test_guard_post_is_person_identified_and_unknown_starter_rejected(self):
		starters.import_starter("guard-post")
		self.assertEqual(frappe.db.get_value("Rental Type", "Guard Post", "identification_mode"), "Person")
		with self.assertRaises(frappe.ValidationError):
			starters.import_starter("../hooks")
