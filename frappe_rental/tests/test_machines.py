"""Printer and copier batch (F297 to F305): print type, brands, parts, per-machine prices, invoice layouts, line text."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, random_string

from frappe_rental.services.billing import invoicing
from frappe_rental.services.contracts import contracts, renewal
from frappe_rental.services.machines import machines, meter_periods
from frappe_rental.services.setup import line_text
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests import test_invoicing as t23
from frappe_rental.tests import test_meters as t_meters
from frappe_rental.tests.test_contracts import make_contract
from frappe_rental.tests.utils import make_customer

T23 = t23.TestInvoicing.__dict__


def allocate(contract: str, unit: str, **kw) -> None:
	"""A live allocation row added straight to the contract (the contract is already active)."""
	idx = frappe.db.count("Rental Contract Allocation", {"parent": contract}) + 1
	frappe.get_doc(
		{
			"doctype": "Rental Contract Allocation",
			"parent": contract,
			"parenttype": "Rental Contract",
			"parentfield": "allocations",
			"idx": idx,
			"allocation_type": "Specific unit",
			"rental_unit": unit,
			"status": "Active",
			**kw,
		}
	).db_insert()


class TestMachineCatalogue(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def test_catalogue_loads_once_and_keeps_your_edits(self):
		machines.install_catalogue(force=True)
		self.assertTrue(frappe.db.exists("Rental Brand", "Kyocera"))
		self.assertEqual(machines.install_catalogue(force=True), {"brands": 0, "parts": 0})
		frappe.db.set_value("Rental Brand", "Kyocera", "brand_name_ar", "كيوسيرا 2")
		machines.install_catalogue()
		self.assertEqual(frappe.db.get_value("Rental Brand", "Kyocera", "brand_name_ar"), "كيوسيرا 2")

	def test_own_brand_and_model_fill_the_print_type(self):
		name = f"Brand {random_string(5)}"
		machines.add_brand(name, None, [{"model_name": "X1", "print_type": "Colour"}])
		with self.assertRaises(frappe.ValidationError):
			machines.add_brand(name)
		machines.add_model(name, "X2", "Mono")
		with self.assertRaises(frappe.ValidationError):
			machines.add_model(name, "x2")
		item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"M {random_string(6)}",
				"rental_type": t16_type(),
				"rate_card": "T16 Card",
			}
		).insert()
		unit = frappe.get_doc(
			{
				"doctype": "Rental Unit",
				"unit_name": f"M {random_string(6)}",
				"rental_item": item.name,
				"brand": name,
				"model_name": "X1",
			}
		).insert()
		self.assertEqual(unit.print_type, "Colour")
		self.assertEqual(line_text.unit_facts(unit.name)["brand"], name)

	def test_part_mapping_and_suggestions_by_print_type(self):
		machines.install_catalogue(force=True)
		self.assertIn("Cyan toner", [p["part_name"] for p in machines.parts("Colour")])
		self.assertNotIn("Cyan toner", [p["part_name"] for p in machines.parts("Mono")])
		code = machines.create_item("Black toner")
		self.assertEqual(machines.create_item("Black toner"), code)  # twice: same Item
		self.assertEqual(frappe.db.get_value("Item", code, ["is_stock_item", "rental_spare_part"]), (1, 1))
		with self.assertRaises(frappe.ValidationError):
			machines.map_part("Drum unit", "No such item")
		self.assertEqual(
			[p["part_name"] for p in machines.parts(mapped="yes") if p["item_code"] == code], ["Black toner"]
		)
		machines.map_part("Black toner", None)
		self.assertFalse(frappe.db.get_value("Rental Part Preset", "Black toner", "item_code"))


def t16_type() -> str:
	return "T16 Device"


class TestLineText(FrappeTestCase):
	def test_render_keeps_unknown_names_and_empty_values(self):
		self.assertEqual(
			line_text.render("{unit} / {brand} {oops}", {"unit": "A1", "brand": None}), "A1 / {oops}"
		)
		self.assertEqual(line_text.unknown("{unit} {x} {y}", "rent"), ["x", "y"])
		p = line_text.preview("{unit} {period}", "rent")
		self.assertEqual(p["text"], "KM-0412 2026-07-01 to 2026-07-31")
		self.assertEqual(line_text.preview("{rate}", "rent")["unknown"], ["rate"])  # over-use only

	def test_contract_beats_type_beats_settings(self):
		ctype = frappe.get_doc(
			{
				"doctype": "Rental Type",
				"type_name": f"LT {random_string(5)}",
				"mode": "Resource",
				"time_unit": "Day",
				"requires_hold": 0,
				"identification_mode": "None",
			}
		).insert()
		self.assertEqual(line_text.template_for("rent", None, ctype.name), "")
		frappe.db.set_single_value("Rental Settings", "rent_line_template", "S {unit}")
		self.assertEqual(line_text.template_for("rent", None, ctype.name), "S {unit}")
		ctype.db_set("rent_line_template", "T {unit}")
		self.assertEqual(line_text.template_for("rent", None, ctype.name), "T {unit}")
		c = make_contract(rental_type=ctype.name, rent_line_template="C {unit}")
		self.assertEqual(line_text.template_for("rent", c.name), "C {unit}")
		c.db_set("rent_line_template", "")
		self.assertEqual(line_text.template_for("rent", c.name), "T {unit}")
		self.assertIsNone(line_text.item_for("overage", c.name))
		ctype.db_set("overage_item", "TYPE-ITEM")
		self.assertEqual(line_text.item_for("overage", c.name), "TYPE-ITEM")
		c.db_set("overage_item", "CONTRACT-ITEM")
		self.assertEqual(line_text.item_for("overage", c.name), "CONTRACT-ITEM")


class TestPerMachineOverage(FrappeTestCase):
	_tax_template = t_meters.TestMeters.__dict__["_tax_template"]
	make_fixtures = t_meters.TestMeters.__dict__["make_fixtures"]
	book = t_meters.TestMeters.__dict__["book"]
	handover = t_meters.TestMeters.__dict__["handover"]
	meter = t_meters.TestMeters.__dict__["meter"]
	read = t_meters.TestMeters.__dict__["read"]
	contract = t_meters.TestMeters.__dict__["contract"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		if not frappe.db.exists("Rental Type", t_meters.t49.TYPE):
			frappe.get_doc(
				{
					"doctype": "Rental Type",
					"type_name": t_meters.t49.TYPE,
					"mode": "Resource",
					"time_unit": "Day",
					"requires_hold": 0,
					"identification_mode": "None",
					"meter_unit": "Km",
					"included_allowance": 100,
					"overage_rate": 2,
				}
			).insert()

	def setUp(self):
		frappe.set_user("Administrator")

	def two_machines(self, **kw):
		c = self.contract(allowance_period="Monthly", **kw)
		colour, uc = self.book(rental_contract=c.name)
		mono, um = self.book(rental_contract=c.name)
		frappe.db.set_value("Rental Unit", uc, "print_type", "Colour")
		allocate(c.name, uc, included_allowance=50, overage_rate=0.5)  # colour: 50 pages, 0.5 a page
		allocate(c.name, um)  # mono: the contract's 100 pages at 2
		self.read(colour, uc, 0, "2026-07-01 00:00")
		self.read(colour, uc, 200, "2026-07-30 00:00")
		self.read(mono, um, 0, "2026-07-01 00:00")
		self.read(mono, um, 130, "2026-07-30 00:00")
		return c, uc, um

	def events(self, c):
		return frappe.get_all(
			"Rental Billable Event",
			filters={"rental_contract": c.name, "event_type": "Overage"},
			fields=["name", "rental_unit", "amount", "description", "status"],
			order_by="amount desc",
		)

	def test_each_machine_has_its_own_allowance_and_rate(self):
		c, uc, um = self.two_machines()
		r = meter_periods.report(c.name, "2026-07-10")
		by = {u["unit"]: u for u in r["units"]}
		self.assertEqual((by[uc]["extra"], by[uc]["rate"], by[uc]["amount"]), (150, 0.5, 75))
		self.assertEqual((by[um]["extra"], by[um]["rate"], by[um]["amount"]), (30, 2, 60))
		self.assertEqual((r["amount"], r["price_each"]), (135, True))
		meter_periods.bill_period(c.name, "2026-07-10")
		meter_periods.bill_period(c.name, "2026-07-20")  # twice: nothing new
		events = self.events(c)
		self.assertEqual([(e.rental_unit, flt(e.amount)) for e in events], [(uc, 75), (um, 60)])

	def test_late_reading_updates_only_that_machine(self):
		c, uc, um = self.two_machines()
		meter_periods.bill_period(c.name, "2026-07-10")
		mono_booking = frappe.db.get_value(
			"Rental Handover", {}, "rental_booking"
		)  # any; use the booking of um
		booking = frappe.db.get_value(
			"Rental Booking Line", {"rental_unit": um, "parenttype": "Rental Booking"}, "parent"
		)
		self.read(frappe.get_doc("Rental Booking", booking), um, 140, "2026-07-30 12:00")
		meter_periods.bill_period(c.name, "2026-07-10")
		self.assertEqual({e.rental_unit: flt(e.amount) for e in self.events(c)}, {uc: 75, um: 80})
		self.assertTrue(mono_booking is None or isinstance(mono_booking, str))

	def test_description_template_and_mapped_item_reach_the_invoice(self):
		c, uc, um = self.two_machines(
			overage_line_template="{unit} {print_type}: {start_reading}-{end_reading} over {allowance}, extra {extra} x {rate}"
		)
		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": f"OVER {random_string(5)}",
				"item_name": "Over copies",
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert()
		c.db_set("overage_item", item.name)
		meter_periods.bill_period(c.name, "2026-07-10")
		desc = {e.rental_unit: e.description for e in self.events(c)}
		self.assertIn(
			f"{frappe.db.get_value('Rental Unit', uc, 'unit_name')} Colour: 0-200 over 50, extra 150 x 0.5",
			desc[uc],
		)
		made = invoicing.invoice_contract_events_all(c.name, "2026-08-01")
		self.assertEqual(len(made), 1)  # Standard layout: one invoice for the contract
		si = frappe.get_doc("Sales Invoice", made[0])
		self.assertEqual({i.item_code for i in si.items}, {item.name})
		self.assertEqual(sorted(flt(i.rate) for i in si.items), [60, 75])
		self.assertEqual({i.rental_unit for i in si.items}, {uc, um})

	def test_per_machine_layout_makes_an_invoice_for_each_machine(self):
		c, uc, um = self.two_machines(invoice_layout="Per machine")
		meter_periods.bill_period(c.name, "2026-07-10")
		made = invoicing.invoice_contract_events_all(c.name, "2026-08-01")
		self.assertEqual(len(made), 2)
		self.assertEqual(
			sorted(flt(frappe.db.get_value("Sales Invoice", m, "net_total")) for m in made), [60, 75]
		)
		self.assertEqual(invoicing.invoice_contract_events_all(c.name, "2026-08-01"), [])  # nothing left

	def test_over_use_is_never_billed_before_the_period_ends(self):
		c, uc, um = self.two_machines()
		meter_periods.bill_period(c.name, "2026-07-10")
		self.assertEqual(
			invoicing.invoice_contract_events_all(c.name, "2026-07-30"), []
		)  # period ends on the 31st
		self.assertEqual(len(invoicing.invoice_contract_events_all(c.name, "2026-07-31")), 1)

	def test_renewal_shows_and_sets_new_machine_prices(self):
		c, uc, um = self.two_machines()
		c.reload()
		c.db_set({"end_date": "2026-12-31", "auto_renew": 1})
		c.reload()
		view = renewal.preview(c, indexation_percent=0)
		rows = {(r.get("row"), r.get("field")): r for r in view["changes"] if r.get("row")}
		colour_row = next(a.name for a in c.allocations if a.rental_unit == uc)
		self.assertEqual(rows[(colour_row, "overage_rate")]["current"], 0.5)
		self.assertEqual(rows[(colour_row, "included_allowance")]["proposed"], 50)
		typed = {
			colour_row: {"overage_rate": 0.6, "included_allowance": 80},
			"contract": {"overage_rate": 2.5},
		}
		view = renewal.preview(c, indexation_percent=0, prices=typed)
		self.assertEqual(
			{(r["row"], r["field"]): r["proposed"] for r in view["changes"] if r.get("row")}[
				(colour_row, "overage_rate")
			],
			0.6,
		)
		new = frappe.get_doc("Rental Contract", renewal.renew(c, indexation_percent=0, prices=typed))
		by_unit = {a.rental_unit: a for a in new.allocations}
		self.assertEqual((by_unit[uc].overage_rate, by_unit[uc].included_allowance), (0.6, 80))
		self.assertEqual(by_unit[um].overage_rate, 0)  # untouched rows copy over
		self.assertEqual(new.overage_rate, 2.5)
		self.assertTrue(
			frappe.db.exists("Comment", {"reference_name": new.name, "content": ["like", "%New prices%"]})
		)
		with self.assertRaises(frappe.ValidationError):
			renewal.preview(c, prices={colour_row: {"overage_rate": -1}})
		with self.assertRaises(frappe.ValidationError):
			renewal.preview(c, prices={colour_row: {"status": 1}})


class TestInvoiceLayouts(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()

	def setUp(self):
		self.customer = make_customer()

	def rent_booking(self, contract: str, machines: int = 1):
		items = []
		for _i in range(machines):
			item = frappe.get_doc(
				{
					"doctype": "Rental Item",
					"item_name": f"LY {random_string(6)}",
					"rental_type": "T16 Device",
					"rate_card": "T16 Card",
				}
			).insert()
			unit = frappe.get_doc(
				{"doctype": "Rental Unit", "unit_name": f"LY {random_string(6)}", "rental_item": item.name}
			).insert()
			items.append({"rental_item": item.name, "rental_unit": unit.name, "qty": 1})
		doc = frappe.get_doc(
			{
				"doctype": "Rental Booking",
				"customer": self.customer,
				"rental_type": "T16 Device",
				"company": self.company,
				"from_datetime": "2026-01-01 00:00",
				"to_datetime": "2026-04-01 00:00",
				"rental_contract": contract,
				"lines": items,
				"billing_plan": [t23.MONTHLY],
			}
		).insert()
		doc.submit()
		doc.reload()
		return doc

	def contract(self, layout):
		c = make_contract(
			customer=self.customer, invoice_layout=layout, start_date="2026-01-01", end_date="2026-12-31"
		)
		contracts.send_for_signature(c)
		contracts.activate(c, "Jane")
		return c

	def invoices_of(self, made):
		return [frappe.get_doc("Sales Invoice", m) for m in made]

	def of_booking(self, booking: str) -> list:
		names = frappe.get_all(
			"Sales Invoice", filters={"rental_booking": booking, "docstatus": 1}, pluck="name"
		)
		return [frappe.get_doc("Sales Invoice", n) for n in names]

	def rent_rows(self, si) -> list:
		return [i for i in si.items if i.rental_unit]

	def test_per_machine_splits_a_multi_machine_booking(self):
		c = self.contract("Per machine")
		b = self.rent_booking(c.name, machines=3)
		invoicing.run_due_invoices("2026-01-15")
		mine = self.of_booking(b.name)
		self.assertEqual(len(mine), 3)
		self.assertEqual({len(self.rent_rows(si)) for si in mine}, {1})
		self.assertEqual(len({self.rent_rows(si)[0].rental_unit for si in mine}), 3)
		self.assertEqual(sum(flt(si.net_total) for si in mine), flt(b.billing_schedule[0].amount))
		invoicing.run_due_invoices("2026-01-16")
		self.assertEqual(len(self.of_booking(b.name)), 3)  # a second run adds nothing
		b.reload()
		self.assertEqual(b.billing_schedule[0].status, "Invoiced")

	def test_separate_layout_puts_all_machines_on_one_rent_invoice(self):
		c = self.contract("Rent and over copies separate")
		a = self.rent_booking(c.name)
		b = self.rent_booking(c.name)
		made = invoicing.run_due_invoices("2026-01-15")
		si = [s for s in self.invoices_of(made) if {i.rental_booking for i in s.items} >= {a.name, b.name}]
		self.assertEqual(len(si), 1)
		self.assertEqual(len(self.rent_rows(si[0])), 2)  # a row for each machine

	def test_combined_layout_carries_the_over_use_on_the_rent_invoice(self):
		c = self.contract("Combined")
		self.rent_booking(c.name)
		self.rent_booking(c.name)
		from frappe_rental.services.billing import billable_events

		billable_events.add(None, "Overage", 40, "Copies June", event_date="2026-01-05", contract=c.name)
		made = invoicing.run_due_invoices("2026-01-15")
		si = [s for s in self.invoices_of(made) if "Copies June" in [i.description for i in s.items]]
		self.assertEqual(len(si), 1)
		self.assertEqual(len(self.rent_rows(si[0])), 2)  # both machines and the over-use on one invoice
		self.assertEqual(
			frappe.db.get_value("Rental Billable Event", {"rental_contract": c.name}, "status"), "Invoiced"
		)

	def test_rent_line_template_writes_the_order_and_invoice_text(self):
		c = self.contract("Standard")
		c.db_set("rent_line_template", "Rent {unit} ({contract}) {period}")
		b = self.rent_booking(c.name)
		made = invoicing.run_due_invoices("2026-01-15")
		si = next(s for s in self.invoices_of(made) if s.rental_booking == b.name)
		unit = frappe.db.get_value(
			"Rental Unit",
			frappe.db.get_value("Rental Booking Line", {"parent": b.name}, "rental_unit"),
			"unit_name",
		)
		self.assertEqual(si.items[0].description, f"Rent {unit} ({c.name}) 2026-01-01 to 2026-01-31")
		so = frappe.get_doc("Sales Order", b.sales_order)
		self.assertTrue(so.items[0].description.startswith(f"Rent {unit} ({c.name}) 2026-01-01"))

	def test_mapped_rent_item_replaces_the_rental_items_own(self):
		c = self.contract("Standard")
		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": f"RENT {random_string(5)}",
				"item_name": "Machine rent",
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert()
		c.db_set("rent_item", item.name)
		b = self.rent_booking(c.name)
		made = invoicing.run_due_invoices("2026-01-15")
		si = next(s for s in self.invoices_of(made) if s.rental_booking == b.name)
		self.assertEqual(si.items[0].item_code, item.name)
