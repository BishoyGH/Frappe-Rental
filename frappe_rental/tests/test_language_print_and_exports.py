"""multi-language catalogue (F077), print layouts (F102), accounting export (F143), scheduled reports
(F132), template editor (F114), import wizard (F214), help search (F216), quote currency in the booking form."""

import csv
import io
import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, random_string

from frappe_rental.api import accounting_export as export_api
from frappe_rental.api import help_center as help_api
from frappe_rental.api import print_layouts as print_api
from frappe_rental.api import scheduled_reports as sched_api
from frappe_rental.api import setup as setup_api
from frappe_rental.api import templates as tmpl_api
from frappe_rental.services.billing import accounting_export
from frappe_rental.services.core import booking_views, public_site
from frappe_rental.services.operations import scheduled_reports
from frappe_rental.services.setup import demo, importer, print_layouts
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests.test_staff_app import make_user


class TestLanguagePrintAndExports(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.data = demo.make_demo()
		cls.tag = random_string(5)

	def tearDown(self):
		frappe.set_user("Administrator")

	# F077
	def test_catalogue_text_follows_the_requested_language(self):
		item = frappe.get_doc("Rental Item", frappe.get_all("Rental Item", pluck="name", limit=1)[0])
		item.translations = []
		item.append("translations", {"language": "ar", "item_name": f"شقة {self.tag}", "description": "وصف"})
		item.append("translations", {"language": "fr", "item_name": f"Appartement {self.tag}"})
		item.save()
		self.assertEqual(
			public_site.translations([item.name], "ar")[item.name]["item_name"], f"شقة {self.tag}"
		)
		self.assertEqual(
			public_site.translations([item.name], "fr-CA")[item.name]["item_name"], f"Appartement {self.tag}"
		)
		self.assertEqual(public_site.translations([item.name], "en"), {})
		self.assertEqual(public_site.translations([item.name], "de"), {})
		self.assertEqual(public_site.page_language("not a code!"), "en")
		rows = [{"name": item.name, "item_name": item.item_name}]
		self.assertEqual(public_site.localise(rows, "ar")[0]["item_name"], f"شقة {self.tag}")
		other = [{"name": item.name, "item_name": item.item_name}]
		self.assertEqual(public_site.localise(other, "de")[0]["item_name"], item.item_name)

	# F102
	def test_print_layouts_installed_and_chosen_per_type(self):
		self.assertEqual(print_layouts.install(), [])  # already installed by migrate; second run adds nothing
		booking = frappe.get_all("Rental Booking", fields=["name", "rental_type"], limit=1)
		if not booking:
			return
		doc = frappe.get_doc("Rental Booking", booking[0].name)
		self.assertEqual(print_layouts.resolve(doc), "Rental Booking Confirmation")
		out = print_api.preview("Rental Booking", doc.name)
		self.assertIn(doc.name, out["html"])
		self.assertIn("download_pdf", out["pdf_url"])
		custom = frappe.get_doc(
			{
				"doctype": "Print Format",
				"name": f"V102 {self.tag}",
				"doc_type": "Rental Booking",
				"module": "Rental",
				"custom_format": 1,
				"print_format_type": "Jinja",
				"html": "<p>CUSTOM {{ doc.name }}</p>",
			}
		).insert()
		frappe.db.set_value("Rental Type", doc.rental_type, "booking_print_format", custom.name)
		try:
			self.assertEqual(print_layouts.resolve(doc), custom.name)
			self.assertIn("CUSTOM", print_api.preview("Rental Booking", doc.name)["html"])
		finally:
			frappe.db.set_value("Rental Type", doc.rental_type, "booking_print_format", None)
		with self.assertRaises(frappe.ValidationError):
			print_api.preview("Customer", "x")

	# F143
	def test_accounting_export_rejects_bad_input(self):
		for args in (
			("2026-01-01", "2026-02-01", "sage"),
			("2026-02-01", "2026-01-01"),
			("2020-01-01", "2026-01-01"),
		):
			with self.assertRaises(frappe.ValidationError):
				accounting_export.export_csv(*args)

	def test_accounting_export_needs_accounts_access(self):
		frappe.set_user(make_user("Rental Agent"))
		with self.assertRaises(frappe.PermissionError):
			export_api.preview("2026-01-01", "2026-02-01")

	# F132
	def test_scheduled_report_sends_through_auto_email_report(self):
		definition = json.dumps({"doctype": "Rental Unit", "columns": ["name", "status"]})
		name = sched_api.save_schedule(
			f"V132 {self.tag}", definition, "a@example.com; b@example.com", "Weekly"
		)["name"]
		doc = frappe.get_doc("Auto Email Report", name)
		self.assertEqual(doc.report, "Rental Builder Report")
		self.assertEqual(doc.email_to.split(), ["a@example.com", "b@example.com"])
		self.assertEqual(json.loads(doc.filters)["_user"], frappe.session.user)
		with patch("frappe.sendmail") as mail:
			out = sched_api.send_now(name)
		kwargs = mail.call_args.kwargs
		self.assertEqual(kwargs["recipients"], ["a@example.com", "b@example.com"])
		self.assertEqual(kwargs["attachments"][0]["fname"], out["file"])
		self.assertIn('"Name","Status"', kwargs["attachments"][0]["fcontent"])
		self.assertTrue(out["file"].endswith(".csv"))
		listed = {r["name"]: r for r in sched_api.list_schedules()["rows"]}
		self.assertEqual(listed[name]["title"], f"V132 {self.tag}")
		self.assertEqual(listed[name]["recipients"], "a@example.com, b@example.com")
		self.assertEqual(json.loads(listed[name]["definition"])["doctype"], "Rental Unit")
		sched_api.toggle_schedule(name, 0)
		self.assertEqual(frappe.db.get_value("Auto Email Report", name, "enabled"), 0)
		sched_api.delete_schedule(name)
		self.assertFalse(frappe.db.exists("Auto Email Report", name))

	def test_scheduled_report_runs_as_its_owner(self):
		definition = json.dumps({"doctype": "Rental Unit", "columns": ["name"]})
		with scheduled_reports.as_user("Guest"):
			self.assertEqual(frappe.session.user, "Guest")
		self.assertNotEqual(frappe.session.user, "Guest")
		agent = make_user("Rental Manager")
		frappe.set_user(agent)
		name = sched_api.save_schedule(f"V132 own {self.tag}", definition, "a@example.com")["name"]
		self.assertEqual(frappe.db.get_value("Auto Email Report", name, "user"), agent)
		doc = frappe.get_doc("Auto Email Report", name)
		doc.user = "Administrator"  # an agent cannot make a schedule run as someone else
		with self.assertRaises(frappe.PermissionError):
			doc.save()

	def test_scheduled_report_rejects_bad_input(self):
		good = json.dumps({"doctype": "Rental Unit"})
		for title, definition, recipients in (
			("V132 bad mail", good, "not-an-email"),
			("V132 no mail", good, ""),
			("V132 bad json", "{", "a@example.com"),
			("V132 no doctype", "{}", "a@example.com"),
			("V132 extra", json.dumps({"doctype": "Rental Unit", "sql": "x"}), "a@example.com"),
		):
			with self.assertRaises(frappe.ValidationError, msg=title):
				sched_api.save_schedule(title, definition, recipients)
		frappe.set_user(make_user("Rental Agent"))
		with self.assertRaises(frappe.PermissionError):
			sched_api.save_schedule("V132 agent", good, "a@example.com")

	# F114
	def test_template_editor_preview_save_and_test_send(self):
		names = [t["name"] for t in tmpl_api.list_templates()]
		self.assertIn("Rental: booking confirmed", names)
		name = "Rental: booking confirmed"
		before = tmpl_api.get_template(name)
		out = tmpl_api.preview_template(
			name, "Hi {{ doc.reference_name }}", "Ref {{ doc.reference_name }} / {{ doc.event }}"
		)
		self.assertIsNone(out["error"])
		self.assertIn("Hi ", out["subject"])
		bad = tmpl_api.preview_template(name, "x", "{% if %}")
		self.assertTrue(bad["error"])
		with self.assertRaises(frappe.ValidationError):
			tmpl_api.save_template(name, "x", "{% if %}")
		saved = tmpl_api.save_template(name, "V114 subject", before["message"])
		self.assertEqual(saved["subject"], "V114 subject")
		tmpl_api.save_template(name, before["subject"], before["message"], before["enabled"])
		with patch("frappe.sendmail") as mail:
			sent = tmpl_api.send_test(name, "Subject", "Body {{ doc.reference_name }}")
		self.assertEqual(mail.call_args.kwargs["recipients"], [sent["sent_to"]])
		self.assertEqual(sent["sent_to"], frappe.db.get_value("User", "Administrator", "email"))
		with self.assertRaises(frappe.DoesNotExistError):
			tmpl_api.get_template("Some other Notification")

	def test_template_editor_is_for_managers_only(self):
		frappe.set_user(make_user("Rental Agent"))
		with self.assertRaises(frappe.PermissionError):
			tmpl_api.list_templates()
		with self.assertRaises(frappe.PermissionError):
			tmpl_api.save_template("Rental: booking confirmed", "x", "y")

	# F214
	def test_import_wizard_maps_headers_and_previews_without_saving(self):
		csv_text = f"Item Name,Type,Location,Rate card\nWiz {self.tag},Apartment,{demo.LOCATION},Demo Apartment Monthly\n"
		guess = importer.suggest_mapping("Rental Item", ["Item Name", "Rental Type", "location", "Banana"])
		self.assertEqual(guess["Item Name"], "item_name")
		self.assertEqual(guess["Rental Type"], "rental_type")
		self.assertEqual(guess["location"], "location")
		self.assertEqual(guess["Banana"], "")
		self.assertEqual(importer.suggest_mapping("Rental Item", ["Type"])["Type"], "rental_type")
		mapping = {
			"Item Name": "item_name",
			"Type": "rental_type",
			"Location": "location",
			"Rate card": "rate_card",
		}
		out = setup_api.import_preview("Rental Item", csv_text, json.dumps(mapping))
		self.assertEqual(out["result"]["errors"], [], out)
		self.assertEqual(len(out["result"]["created"]), 1)
		self.assertFalse(frappe.db.exists("Rental Item", {"item_name": f"Wiz {self.tag}"}))
		done = setup_api.import_mapped("Rental Item", csv_text, json.dumps(mapping))
		self.assertEqual(len(done["created"]), 1)
		self.assertTrue(frappe.db.exists("Rental Item", {"item_name": f"Wiz {self.tag}"}))
		with self.assertRaises(frappe.ValidationError):
			importer.apply_mapping(csv_text, {"Item Name": "item_name", "Type": "item_name"})
		with self.assertRaises(frappe.ValidationError):
			importer.apply_mapping(csv_text, {})
		self.assertTrue(importer.preview("Rental Item", csv_text, {"Item Name": "bogus"})["error"])

	# F216
	def test_help_search_ranks_titles_and_rejects_bad_slugs(self):
		hits = help_api.search("import csv")
		self.assertEqual(hits[0]["slug"], "import-data")
		self.assertGreater(len(help_api.search("")), 5)
		self.assertEqual(help_api.search("zzzzqqq"), [])
		self.assertIn("Import", help_api.article("import-data")["title"])
		for bad in ("../etc/passwd", "nope", ""):
			with self.assertRaises(frappe.DoesNotExistError):
				help_api.article(bad)
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			help_center_guest = help_api.search("x")
			return help_center_guest

	# Quote currency choices for the booking form
	def test_booking_options_list_currencies(self):
		self.assertIn(frappe.db.get_default("currency") or "USD", booking_views.options()["currencies"])


class TestAccountingExport(FrappeTestCase):
	"""Needs the T16 fixtures (company, accounts, tax), like the invoicing tests."""

	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def test_journal_balances_in_every_format(self):
		from frappe_rental.services.billing import invoicing
		from frappe_rental.tests.test_invoicing import TestInvoicing

		doc = TestInvoicing.monthly_booking(self, start="2026-03-01 00:00", end="2026-05-01 00:00")
		invoicing.run_due_invoices("2026-03-15")
		start, end = str(add_days(getdate(), -5)), str(add_days(getdate(), 5))
		lines = accounting_export.journal_lines(start, end)
		self.assertTrue(lines)
		self.assertAlmostEqual(sum(r.debit for r in lines), sum(r.credit for r in lines), places=2)
		self.assertTrue(all(r.voucher_no for r in lines), doc.name)
		generic = list(csv.reader(io.StringIO(accounting_export.export_csv(start, end))))
		self.assertEqual(len(generic) - 1, len(lines))
		xero = list(csv.reader(io.StringIO(accounting_export.export_csv(start, end, "xero"))))
		self.assertAlmostEqual(sum(float(r[5]) for r in xero[1:]), 0, places=2)  # signed amounts net to zero
		qb = list(csv.reader(io.StringIO(accounting_export.export_csv(start, end, "quickbooks"))))
		self.assertEqual(qb[0][0], "Journal No")
		self.assertEqual(len(qb), len(generic))
		summary = export_api.preview(start, end)
		self.assertGreaterEqual(summary["invoices"], 1)
		self.assertAlmostEqual(summary["debit"], summary["credit"], places=2)
		self.assertEqual(accounting_export.journal_lines("2020-01-01", "2020-01-31"), [])
