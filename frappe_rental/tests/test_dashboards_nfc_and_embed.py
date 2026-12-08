"""custom dashboards (F138), NFC tags (F166), booking widget (F079), template gallery (F215)."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.api import dashboard as dash_api
from frappe_rental.api import embed as embed_api
from frappe_rental.api import setup as setup_api
from frappe_rental.services.core import embed, unit
from frappe_rental.services.operations import dashboards
from frappe_rental.services.setup import demo, sample_data
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests.test_staff_app import make_user


class TestDashboardsNfcAndEmbed(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()

	def setUp(self):
		self.data = (
			demo.make_demo()
		)  # idempotent; other tests (the gallery clears samples) may have removed rows

	def tearDown(self):
		frappe.set_user("Administrator")

	# F138
	def test_default_layout_has_every_tile(self):
		frappe.db.delete("Rental Dashboard Layout")
		out = dash_api.layout()
		self.assertEqual(out["source"], "default")
		self.assertEqual([t["key"] for t in out["tiles"]], list(dashboards.TILES))

	def test_user_layout_orders_hides_and_completes(self):
		frappe.db.delete("Rental Dashboard Layout")
		email = make_user("Rental Agent")
		frappe.set_user(email)
		out = dash_api.save_layout(
			json.dumps([{"key": "board_overdue"}, {"key": "kpi_revenue", "hidden": 1}])
		)
		self.assertEqual(out["source"], "user")
		keys = [t["key"] for t in out["tiles"]]
		self.assertEqual(keys[:2], ["board_overdue", "kpi_revenue"])
		self.assertEqual(len(keys), len(dashboards.TILES))  # tiles left out come back at the end
		self.assertEqual(out["tiles"][1]["hidden"], 1)
		dash_api.save_layout(json.dumps([{"key": "kpi_out"}]))  # saving twice updates, never duplicates
		self.assertEqual(frappe.db.count("Rental Dashboard Layout", {"user": email}), 1)
		self.assertEqual(dash_api.reset_layout()["source"], "default")
		self.assertEqual(dash_api.reset_layout()["source"], "default")  # idempotent

	def test_unknown_tile_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			dashboards.save_layout([{"key": "nope"}])

	def test_role_layout_needs_manager_and_applies_to_that_role(self):
		frappe.db.delete("Rental Dashboard Layout")
		agent = make_user("Rental Agent")
		manager = make_user("Rental Manager")
		frappe.set_user(agent)
		with self.assertRaises(frappe.PermissionError):
			dash_api.save_layout(json.dumps([{"key": "kpi_out"}]), scope="Role", role="Rental Agent")
		frappe.set_user(manager)
		dash_api.save_layout(json.dumps([{"key": "kpi_out"}]), scope="Role", role="Rental Agent")
		frappe.set_user(agent)
		out = dash_api.layout()
		self.assertEqual(out["source"], "role:Rental Agent")
		self.assertEqual(out["tiles"][0]["key"], "kpi_out")
		mine = dash_api.save_layout(json.dumps([{"key": "kpi_active"}]))  # the user's own layout wins
		self.assertEqual(mine["source"], "user")

	# F166
	def test_unit_is_found_by_its_nfc_tag(self):
		item = self.data["items"]["Apartment"]
		tag = f"04:{random_string(8).upper()}"
		doc = frappe.get_doc(
			{
				"doctype": "Rental Unit",
				"unit_name": f"NFC {random_string(5)}",
				"rental_item": item,
				"location": self.data["location"],
				"nfc_tag": tag,
			}
		).insert()
		self.assertEqual(unit.find_unit(tag), doc.name)
		self.assertIsNone(unit.find_unit(tag + "X"))
		other = frappe.get_doc(
			{
				"doctype": "Rental Unit",
				"unit_name": f"NFC {random_string(5)}",
				"rental_item": item,
				"location": self.data["location"],
				"nfc_tag": tag,
			}
		)
		with self.assertRaises(frappe.UniqueValidationError):
			other.insert()

	# F079
	def test_embed_origins_snippet_and_headers(self):
		with self.assertRaises(frappe.ValidationError):
			embed_api.save_origins("not-a-site")
		with self.assertRaises(frappe.ValidationError):
			embed_api.save_origins("https://a.com; script-src *")
		out = embed_api.save_origins("https://shop.example.com/\nhttp://localhost:3000")
		self.assertEqual(out["allowed_origins"], ["https://shop.example.com", "http://localhost:3000"])
		self.assertIn("rental_embed.js", out["script"])
		item = self.data["items"]["Apartment"]
		self.assertIn(f'data-item="{item}"', embed_api.get(item)["script"])
		with self.assertRaises(frappe.ValidationError):
			embed.snippet("No such item")

		response = frappe._dict(headers={"X-Frame-Options": "SAMEORIGIN"})
		embed.after_request(response, frappe._dict(path="/rental/embed"))
		self.assertNotIn("X-Frame-Options", response.headers)
		self.assertEqual(
			response.headers["Content-Security-Policy"],
			"frame-ancestors 'self' https://shop.example.com http://localhost:3000",
		)
		other = frappe._dict(headers={"X-Frame-Options": "SAMEORIGIN"})
		embed.after_request(other, frappe._dict(path="/rental/bookings"))
		self.assertEqual(other.headers, {"X-Frame-Options": "SAMEORIGIN"})
		embed_api.save_origins("")
		self.assertEqual(embed.frame_ancestors(embed.allowed_origins()), "frame-ancestors 'self'")

	def test_embed_page_is_public_and_script_ships(self):
		from frappe_rental.www.rental import is_portal_path

		self.assertTrue(is_portal_path("/rental/embed"))
		self.assertTrue(frappe.get_app_path("frappe_rental", "public", "js", "rental_embed.js"))

	# F215
	def test_template_gallery_lists_four_and_applies_idempotently(self):
		self.make_fixtures()
		sample_data.clear()
		gallery = setup_api.template_gallery()
		self.assertEqual({g["key"] for g in gallery}, {"hotel", "cars", "equipment", "studio"})
		for g in gallery:
			self.assertTrue(g["icon"] and g["blurb"] and g["types"])
		first = setup_api.wizard_apply("hotel")
		self.assertTrue(first["items"])
		again = setup_api.wizard_apply("hotel")
		self.assertEqual(again["items"], [])
		self.assertEqual(frappe.db.count("Rental Item", {"item_name": "Sample double room"}), 1)
