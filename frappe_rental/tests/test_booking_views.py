import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.api import attachments as attachments_api
from frappe_rental.api import booking as api
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.setup import recurrence
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests.test_lifecycle import make_type
from frappe_rental.tests.test_staff_app import make_user
from frappe_rental.tests.utils import make_customer


class TestBookingViews(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = ensure_setup_complete()
		create_defaults()
		currency = frappe.db.get_value("Company", company, "default_currency")
		if not frappe.db.exists("Rental Rate Card", "T18 Card"):
			frappe.get_doc(
				{
					"doctype": "Rental Rate Card",
					"card_name": "T18 Card",
					"currency": currency,
					"rates": [{"time_unit": "Day", "rate": 100}],
				}
			).insert()
		cls.rtype = make_type("T18 Type", requires_hold=0)
		cls.customer = make_customer()
		cls.item = (
			frappe.get_doc(
				{
					"doctype": "Rental Item",
					"item_name": f"T18 Kit {random_string(4)}",
					"rental_type": cls.rtype,
					"rate_card": "T18 Card",
				}
			)
			.insert()
			.name
		)

	def tearDown(self):
		frappe.set_user("Administrator")

	def unit(self):
		return (
			frappe.get_doc(
				{"doctype": "Rental Unit", "unit_name": f"T18 {random_string(6)}", "rental_item": self.item}
			)
			.insert()
			.name
		)

	def create(self, start="2026-07-01 10:00", end="2026-07-03 10:00", hold=0, source=None):
		return api.create(
			{
				"customer": self.customer,
				"rental_type": self.rtype,
				"from_datetime": start,
				"to_datetime": end,
				"source": source,
				"lines": [{"rental_item": self.item, "rental_unit": self.unit()}],
			},
			hold=hold,
		)["name"]

	def test_create_and_detail(self):
		name = self.create()
		detail = api.get_detail(name)
		self.assertEqual(detail["status"], "Draft")
		self.assertEqual(detail["lines"][0]["rental_item"], self.item)
		self.assertTrue(detail["lines"][0]["item_name"].startswith("T18 Kit"))
		self.assertEqual(detail["grand_total"], 200)
		self.assertIn("confirm", detail["actions"])
		self.assertEqual(detail["activity"][-1]["text"], "Booking created")

	def test_create_with_hold_and_activity(self):
		name = self.create(start="2026-07-10 10:00", end="2026-07-11 10:00", hold=1)
		detail = api.get_detail(name)
		self.assertEqual(detail["status"], "Hold")
		self.assertIn("cancel", detail["actions"])
		self.assertIn("cancel", detail["actions"])
		doc = frappe.get_doc("Rental Booking", name)
		doc.status = "Draft"
		doc.save(ignore_version=False)
		doc.add_comment("Comment", "<p>Called the customer</p>")
		texts = [e["text"] for e in api.get_detail(name)["activity"]]
		self.assertIn("Status set to Draft", texts)
		self.assertIn("Called the customer", texts)
		api.confirm(name)
		detail = api.get_detail(name)
		self.assertEqual(detail["status"], "Confirmed")
		self.assertIn("invoice", detail["actions"])

	def test_notes_and_mentions(self):
		name = self.create()
		colleague = make_user("Rental Manager")
		outsider = make_user()
		out = api.add_note(name, f"Check the keys <b> @{colleague} @{outsider} @nobody@example.com")
		self.assertEqual(out["mentioned"], [colleague])
		texts = [e["text"] for e in api.get_detail(name)["activity"]]
		self.assertTrue(any("Check the keys" in t for t in texts))
		self.assertTrue(
			frappe.db.exists(
				"Notification Log", {"for_user": colleague, "document_name": name, "type": "Mention"}
			)
		)
		with self.assertRaises(frappe.ValidationError):
			api.add_note(name, "   ")
		frappe.set_user(outsider)
		with self.assertRaises(frappe.PermissionError):
			api.add_note(name, "hello")

	def test_attachments(self):
		import base64

		name = self.create()
		png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode()
		out = attachments_api.add_file("Rental Booking", name, "Damage photo.png", png)
		self.assertTrue(out["file_name"].endswith(".png"))
		self.assertEqual(frappe.db.get_value("File", out["name"], "is_private"), 1)
		self.assertEqual(
			[f["name"] for f in attachments_api.list_files("Rental Booking", name)], [out["name"]]
		)
		frappe.set_user(make_user())
		with self.assertRaises(frappe.PermissionError):
			attachments_api.list_files("Rental Booking", name)

	def test_booking_templates(self):
		name = self.create(start="2028-08-01 10:00", end="2028-08-03 10:00")
		label = f"Weekend {random_string(4)}"
		template = api.save_template(name, label)["template"]
		self.assertEqual(frappe.db.get_value("Rental Booking Template", template, "duration_hours"), 48)
		made = api.create_from_template(template, self.customer, "2028-09-05 10:00")
		fresh = frappe.get_doc("Rental Booking", made["name"])
		self.assertEqual(str(fresh.to_datetime), "2028-09-07 10:00:00")
		self.assertEqual([ln.rental_item for ln in fresh.lines], [self.item])
		with self.assertRaises(frappe.ValidationError):
			api.save_template(name, "  ")
		bad = frappe.get_doc("Rental Booking Template", template)
		bad.lines_json = "[]"
		with self.assertRaises(frappe.ValidationError):
			bad.validate()

	def test_group_labels_split_the_total(self):
		name = api.create(
			{
				"customer": self.customer,
				"rental_type": self.rtype,
				"from_datetime": "2026-09-01 10:00",
				"to_datetime": "2026-09-03 10:00",
				"lines": [
					{"rental_item": self.item, "rental_unit": self.unit(), "group_label": "Sales team"},
					{"rental_item": self.item, "rental_unit": self.unit(), "group_label": "Sales team"},
					{"rental_item": self.item, "rental_unit": self.unit(), "group_label": "Finance"},
					{"rental_item": self.item, "rental_unit": self.unit()},
				],
			}
		)["name"]
		detail = api.get_detail(name)
		groups = {g["group"]: g for g in detail["groups"]}
		self.assertEqual(groups["Sales team"]["lines"], 2)
		self.assertEqual(groups["Sales team"]["amount"], 2 * groups["Finance"]["amount"])
		self.assertEqual(detail["groups"][-1]["group"], "")  # unlabelled last
		self.assertEqual(sum(g["amount"] for g in detail["groups"]), detail["net_total"])

	def test_recurring_series_skips_busy_weeks_and_is_idempotent(self):
		unit = self.unit()
		data = {
			"customer": self.customer,
			"rental_type": self.rtype,
			"from_datetime": "2026-10-05 10:00",
			"to_datetime": "2026-10-06 10:00",
			"lines": [{"rental_item": self.item, "rental_unit": unit}],
		}
		# the second Monday is already taken by someone else
		api.create({**data, "from_datetime": "2026-10-12 10:00", "to_datetime": "2026-10-13 10:00"}, hold=1)
		out = api.create_series(data, "Weekly", 3, series_id="s-t-1")
		self.assertEqual(len(out["created"]), 2)
		self.assertEqual(len(out["conflicts"]), 1)
		self.assertIn("2026-10-12", str(out["conflicts"][0]["from_datetime"]))
		starts = [str(frappe.db.get_value("Rental Booking", n, "from_datetime")) for n in out["created"]]
		self.assertEqual([s[:10] for s in starts], ["2026-10-05", "2026-10-19"])
		again = api.create_series(data, "Weekly", 3, series_id="s-t-1")
		self.assertEqual(again["created"], out["created"])
		monthly = recurrence.occurrences("2026-01-31 10:00", "2026-02-01 10:00", "Monthly", 3)
		self.assertEqual([str(m[0])[:10] for m in monthly], ["2026-01-31", "2026-02-28", "2026-03-31"])
		for bad in (
			dict(frequency="Daily", count=3),
			dict(frequency="Weekly", count=1),
			dict(frequency="Weekly", count=500),
		):
			with self.subTest(bad), self.assertRaises(frappe.ValidationError):
				api.create_series(data, **bad)

	def test_create_requires_lines(self):
		with self.assertRaises(frappe.ValidationError):
			api.create({"customer": self.customer, "rental_type": self.rtype, "lines": []})

	def test_list_filters_sort_and_groups(self):
		a = self.create(start="2026-08-01 10:00", end="2026-08-02 10:00")
		b = self.create(start="2026-08-05 10:00", end="2026-08-06 10:00", hold=1)
		out = api.get_list(
			filters={"rental_type": self.rtype, "from_date": "2026-08-01", "to_date": "2026-08-31"},
			order_by="from_datetime",
			order="asc",
			group_by="status",
		)
		names = [r.name for r in out["rows"]]
		self.assertEqual(names[:2], [a, b])
		self.assertEqual(out["total"], len(names))
		self.assertTrue(out["rows"][0].item.startswith("T18 Kit"))
		groups = {g["value"]: g["count"] for g in out["groups"]}
		self.assertGreaterEqual(groups.get("Hold", 0), 1)
		held = api.get_list(filters=frappe.as_json({"status": "Hold", "search": b}))
		self.assertEqual([r.name for r in held["rows"]], [b])

	def test_rebook_copies_items_on_new_dates(self):
		first = self.create(start="2026-11-01 10:00", end="2026-11-02 10:00", hold=1)
		out = api.rebook(first, "2026-11-10 10:00", "2026-11-11 10:00")
		self.assertNotEqual(out["name"], first)
		copy = frappe.get_doc("Rental Booking", out["name"])
		original = frappe.get_doc("Rental Booking", first)
		self.assertEqual((copy.customer, copy.rental_type), (original.customer, original.rental_type))
		self.assertEqual(copy.lines[0].rental_item, original.lines[0].rental_item)
		self.assertEqual(copy.lines[0].rental_unit, original.lines[0].rental_unit)  # free on the new dates
		again = api.rebook(first, "2026-11-01 12:00", "2026-11-02 12:00")  # overlaps the original
		busy = frappe.get_doc("Rental Booking", again["name"])
		self.assertFalse(busy.lines[0].rental_unit)
		with self.assertRaises(frappe.ValidationError):
			api.rebook(first, "2026-11-12 10:00", "2026-11-11 10:00")

	def test_bulk_actions_report_each_booking(self):
		a = self.create(start="2026-12-05 10:00", end="2026-12-06 10:00")
		b = self.create(start="2026-12-08 10:00", end="2026-12-09 10:00")
		out = api.bulk_action([a, b, "NO-SUCH-BOOKING", a], "hold")
		self.assertEqual(out["done"], [a, b])  # duplicates run once
		self.assertEqual([f["name"] for f in out["failed"]], ["NO-SUCH-BOOKING"])
		self.assertEqual(frappe.db.get_value("Rental Booking", b, "status"), "Hold")
		again = api.bulk_action([a], "hold")  # already held
		self.assertEqual(again["done"] + [f["name"] for f in again["failed"]], [a])
		tagged = api.bulk_action([a, b], "tag", tag="vip")
		self.assertEqual(tagged["done"], [a, b])
		self.assertIn("vip", (frappe.db.get_value("Rental Booking", a, "_user_tags") or ""))
		cancelled = api.bulk_action([a, b], "cancel")
		self.assertEqual(cancelled["done"], [a, b])
		for bad in (
			lambda: api.bulk_action([], "hold"),
			lambda: api.bulk_action([a], "explode"),
			lambda: api.bulk_action([a], "tag"),
		):
			with self.assertRaises(frappe.ValidationError):
				bad()

	def test_export_list_csv(self):
		name = self.create(start="2027-02-01 10:00", end="2027-02-02 10:00", source="Phone")
		text = api.export_list(filters={"rental_type": self.rtype, "source": "Phone"})
		lines = text.strip().splitlines()
		self.assertTrue(lines[0].startswith("name,customer,"))
		self.assertTrue(any(line.startswith(name) for line in lines[1:]))
		self.assertEqual(len([ln for ln in lines[1:] if "Phone" not in ln]), 0)
		with self.assertRaises(frappe.ValidationError):
			api.export_list(filters={"owner": "x"})

	def test_booking_source_filter_and_grouping(self):
		a = self.create(start="2026-10-01 10:00", end="2026-10-02 10:00", source="Walk-in")
		b = self.create(start="2026-10-05 10:00", end="2026-10-06 10:00", source="Partner")
		out = api.get_list(filters={"rental_type": self.rtype, "source": "Walk-in"}, group_by="source")
		self.assertEqual([r.name for r in out["rows"]], [a])
		self.assertEqual(out["rows"][0].source, "Walk-in")
		groups = {
			g["value"] for g in api.get_list(filters={"rental_type": self.rtype}, group_by="source")["groups"]
		}
		self.assertTrue({"Walk-in", "Partner"} <= groups)
		self.assertIn("Partner", api.list_options()["sources"])
		self.assertTrue(b)

	def test_list_rejects_unknown_inputs(self):
		with self.assertRaises(frappe.ValidationError):
			api.get_list(filters={"owner": "x"})
		with self.assertRaises(frappe.ValidationError):
			api.get_list(order_by="name; drop table")
		with self.assertRaises(frappe.ValidationError):
			api.get_list(group_by="owner")
		with self.assertRaises(frappe.ValidationError):
			api.get_list(filters={"status": "Bogus"})

	def test_options(self):
		opts = api.list_options()
		self.assertIn("Hold", opts["statuses"])
		self.assertIn(self.rtype, opts["rental_types"])

	def test_permissions(self):
		name = self.create(start="2026-09-01 10:00", end="2026-09-02 10:00")
		frappe.set_user(make_user())
		with self.assertRaises(frappe.PermissionError):
			api.get_list()
		with self.assertRaises(frappe.PermissionError):
			api.get_detail(name)
		with self.assertRaises(frappe.PermissionError):
			api.create({"lines": [{"rental_item": self.item}]})
		frappe.set_user("Administrator")
		frappe.set_user(make_user("Rental Accountant"))
		self.assertIn(name, [r.name for r in api.get_list(page_length=500)["rows"]])
		detail = api.get_detail(name)
		self.assertEqual(detail["actions"], [])
		with self.assertRaises(frappe.PermissionError):
			api.create({"lines": [{"rental_item": self.item}]})

	def test_search_link(self):
		rows = api.search_link("Rental Item", "T18 Kit")
		self.assertIn(self.item, [r["value"] for r in rows])
		unit = self.unit()
		self.assertIn(unit, [r["value"] for r in api.search_link("Rental Unit", "", rental_item=self.item)])
		with self.assertRaises(frappe.ValidationError):
			api.search_link("User", "")
