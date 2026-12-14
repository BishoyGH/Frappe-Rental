import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import rental_item as svc
from frappe_rental.services.setup.setup import create_defaults


def make_type(name="T07 Camera", **kw):
	if not frappe.db.exists("Rental Type", name):
		frappe.get_doc(
			{"doctype": "Rental Type", "type_name": name, "mode": "Resource", "time_unit": "Day", **kw}
		).insert()
	return name


def make_rental_item(item_name="T07 Canon R5", **kw):
	item_name = f"{item_name} {frappe.generate_hash(length=5)}"  # a DDL commit in one test keeps its rows
	return frappe.get_doc(
		{"doctype": "Item", "item_name": item_name, "rental_type": make_type(), **kw}
	).insert()


class TestRentalItem(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = ensure_setup_complete()
		create_defaults()

	def test_item_from_name_and_type_is_non_stock_with_income_account(self):
		doc = make_rental_item(description="Full-frame body")
		self.assertTrue(doc.name.startswith("T07 Canon R5"))
		self.assertEqual(doc.item_code, doc.name)
		self.assertEqual(doc.is_stock_item, 0)
		self.assertEqual(doc.description, "Full-frame body")
		if frappe.db.exists("Item Group", "Rentals"):
			self.assertEqual(doc.item_group, "Rentals")
		expected = frappe.db.get_single_value("Rental Settings", "rental_income_account")
		company = frappe.db.get_single_value("Rental Settings", "default_company")
		if expected:
			row = next(r for r in doc.item_defaults if r.company == company)
			self.assertEqual(row.income_account, expected)

	def test_resave_keeps_one_item(self):
		doc = make_rental_item()
		count = frappe.db.count("Item")
		doc.item_name = "T07 Canon R5 Mk II"
		doc.save()
		doc.save()
		self.assertEqual(frappe.db.count("Item"), count)
		self.assertEqual(len([r for r in doc.item_defaults if r.income_account]), len(doc.item_defaults))

	def test_item_without_rental_type_is_untouched(self):
		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "T07 Plain",
				"item_group": svc._item_group(),
				"stock_uom": svc._stock_uom(),
			}
		).insert()
		self.assertEqual(item.is_stock_item, 1)

	def test_first_image_becomes_item_image(self):
		doc = make_rental_item(
			"T07 Pictured", rental_images=[{"image": "/files/a.png"}, {"image": "/files/b.png"}]
		)
		self.assertEqual(doc.image, "/files/a.png")

	def test_rental_tables_and_fields_live_on_item(self):
		meta = frappe.get_meta("Item")
		for field in (
			"rental_type",
			"rental_location",
			"rate_card",
			"capacity_people",
			"rental_images",
			"rental_amenities",
			"rental_attributes",
			"rental_translations",
		):
			self.assertTrue(meta.has_field(field), field)
		doc = make_rental_item("T07 Villa", rental_amenities=[{"amenity": "Pool"}], capacity_people=6)
		self.assertEqual(doc.rental_amenities[0].amenity, "Pool")

	def test_type_income_account_overrides_settings(self):
		settings_acc = frappe.db.get_single_value("Rental Settings", "rental_income_account")
		other = frappe.db.get_value(
			"Account",
			{"company": self.company, "root_type": "Income", "is_group": 0, "name": ["!=", settings_acc]},
			"name",
		)
		if not other:
			self.skipTest("needs a second income account")
		make_type("T07 Override", income_account=other)
		self.assertEqual(svc.income_account("T07 Override"), other)
		self.assertEqual(svc.income_account(make_type()), settings_acc)

	@staticmethod
	def _drop_boat_type():
		"""The type adds a Custom Field (DDL commits the transaction), so rollback cannot undo it: clean by hand."""
		for field in frappe.get_all("Custom Field", {"fieldname": "t07_length_m"}, pluck="name"):
			frappe.delete_doc("Custom Field", field, force=True)
		if frappe.db.exists("Rental Type", "T07 Boat"):
			frappe.delete_doc("Rental Type", "T07 Boat", force=True)
		frappe.db.commit()
		frappe.clear_cache(doctype="Rental Item")

	def test_type_custom_field_shows_in_form(self):
		self._drop_boat_type()  # a leftover from an interrupted run must not break this one
		self.addCleanup(self._drop_boat_type)
		frappe.get_doc(
			{
				"doctype": "Rental Type",
				"type_name": "T07 Boat",
				"mode": "Resource",
				"time_unit": "Day",
				"custom_fields": [
					{
						"applies_to": "Item",
						"label": "Length",
						"fieldname": "t07_length_m",
						"fieldtype": "Float",
					}
				],
			}
		).insert()
		self.assertTrue(frappe.get_meta("Item").has_field("t07_length_m"))
		doc = make_rental_item("T07 Sailboat", t07_length_m=9.5)
		self.assertEqual(frappe.db.get_value("Item", doc.name, "t07_length_m"), 9.5)
