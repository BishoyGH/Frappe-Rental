"""Split stay, item swap and split billing (F014, F046, F047)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, nowdate, random_string

from frappe_rental.services.billing import invoicing, split_billing
from frappe_rental.services.core import credit, split_stay
from frappe_rental.tests import test_erpnext_sync as t16
from frappe_rental.tests.utils import make_customer


class TestStayChanges(FrappeTestCase):
	_tax_template = t16.TestErpnextSync.__dict__["_tax_template"]
	make_fixtures = t16.TestErpnextSync.__dict__["make_fixtures"]
	booking = t16.TestErpnextSync.booking

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.make_fixtures()
		currency = frappe.db.get_value("Company", cls.company, "default_currency")
		if not frappe.db.exists("Rental Rate Card", "T-Y Premium"):
			frappe.get_doc(
				{
					"doctype": "Rental Rate Card",
					"card_name": "T-Y Premium",
					"currency": currency,
					"rates": [{"time_unit": "Day", "rate": 200}],
					"charges": [{"charge": "T16 Cleaning"}],
				}
			).insert()

	def second_unit(self, item=None, card="T16 Card"):
		item = (
			item
			or frappe.get_doc(
				{
					"doctype": "Rental Item",
					"item_name": f"TY {random_string(6)}",
					"rental_type": "T16 Device",
					"rate_card": card,
				}
			)
			.insert()
			.name
		)
		unit = frappe.get_doc(
			{"doctype": "Rental Unit", "unit_name": f"TY {random_string(6)}", "rental_item": item}
		).insert()
		return item, unit.name

	def cache(self, booking):
		return frappe.get_all(
			"Rental Availability Cache",
			filters={"source_name": booking},
			fields=["rental_unit", "busy_from", "busy_to"],
			order_by="busy_from asc",
		)

	# F014
	def test_move_splits_reservation_between_units(self):
		doc = self.booking(taxes=False)
		line = doc.lines[0]
		_, other = self.second_unit(line.rental_item)
		old = line.rental_unit
		split_stay.move(doc.name, 1, other, "2026-05-02 10:00", "Noise")
		rows = self.cache(doc.name)
		self.assertEqual([r.rental_unit for r in rows], [old, other])
		self.assertEqual(str(rows[0].busy_to), "2026-05-02 10:00:00")
		self.assertEqual(frappe.db.get_value("Rental Booking Line", line.name, "rental_unit"), other)
		self.assertEqual(len(split_stay.history(doc.name)), 1)
		with self.assertRaises(frappe.ValidationError):
			split_stay.move(doc.name, 1, other, "2026-05-03 10:00")  # already there

	def test_move_refused_when_target_busy(self):
		doc = self.booking(taxes=False)
		item = doc.lines[0].rental_item
		other_doc = self.booking(taxes=False)
		busy_unit = other_doc.lines[0].rental_unit
		frappe.db.set_value("Rental Unit", busy_unit, "rental_item", item)
		frappe.db.set_value("Rental Booking Line", other_doc.lines[0].name, "rental_item", item)
		with self.assertRaises(frappe.ValidationError):
			split_stay.move(doc.name, 1, busy_unit, "2026-05-02 10:00")
		self.assertEqual(len(self.cache(doc.name)), 1)  # untouched

	def test_move_must_fall_inside_stay(self):
		doc = self.booking(taxes=False)
		_, other = self.second_unit(doc.lines[0].rental_item)
		with self.assertRaises(frappe.ValidationError):
			split_stay.move(doc.name, 1, other, "2026-06-01 10:00")

	# F046
	def test_upgrade_queues_charge_downgrade_gives_credit(self):
		doc = self.booking(taxes=False)  # 3 days at 100
		item, unit = self.second_unit(card="T-Y Premium")
		quote = split_stay.quote_swap(doc.name, 1, item, "2026-05-02 10:00")
		self.assertEqual(quote["difference"], 200)  # 2 days left, 100 more per day
		result = split_stay.swap(doc.name, 1, item, unit, "2026-05-02 10:00", "Wants more space")
		self.assertEqual(result["amount"], 200)
		event = frappe.get_doc("Rental Billable Event", {"rental_booking": doc.name, "event_type": "Upgrade"})
		self.assertEqual(flt(event.amount), 200)
		self.assertEqual(frappe.db.get_value("Rental Booking Line", doc.lines[0].name, "rental_item"), item)
		# back down again a day later: one day left, 100 less
		before = credit.balance(doc.customer)
		down = split_stay.swap(doc.name, 1, doc.lines[0].rental_item, None, "2026-05-03 10:00")
		self.assertEqual(down["amount"], -100)
		self.assertEqual(credit.balance(doc.customer), flt(before + 100, 2))

	def test_swap_needs_a_free_unit_and_same_type(self):
		doc = self.booking(taxes=False)
		item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"TY {random_string(6)}",
				"rental_type": "T16 Pool",
				"rate_card": "T16 Card",
			}
		).insert()
		with self.assertRaises(frappe.ValidationError):
			split_stay.swap(doc.name, 1, item.name, None, "2026-05-02 10:00")
		empty = self.second_unit()[0]
		frappe.db.set_value("Rental Unit", {"rental_item": empty}, "status", "Retired")
		with self.assertRaises(frappe.ValidationError):
			split_stay.swap(doc.name, 1, empty, None, "2026-05-02 10:00")

	# F047
	def test_payer_shares_validate(self):
		doc = self.booking(taxes=False, submit=False)
		other = frappe._dict(name=make_customer())
		doc.set(
			"payers",
			[{"customer": self.customer, "share_percent": 60}, {"customer": other.name, "share_percent": 30}],
		)
		with self.assertRaises(frappe.ValidationError):
			doc.save()
		doc.set(
			"payers",
			[
				{"customer": self.customer, "share_percent": 60},
				{"customer": self.customer, "share_percent": 40},
			],
		)
		with self.assertRaises(frappe.ValidationError):
			doc.save()
		self.assertEqual(split_billing.shares(100, [33.33, 33.33, 33.34]), [33.33, 33.33, 33.34])
		self.assertEqual(sum(split_billing.shares(10.01, [50, 50])), 10.01)

	def test_invoice_is_written_once_per_payer(self):
		other = frappe._dict(name=make_customer())
		doc = self.booking(taxes=True, submit=False)
		doc.set(
			"payers",
			[
				{"customer": self.customer, "share_percent": 70, "reference": "PO-9"},
				{"customer": other.name, "share_percent": 30},
			],
		)
		doc.save()
		doc.submit()
		doc.reload()
		invoicing.run_due_invoices(nowdate())
		rows = split_billing.invoices(doc.name)
		self.assertEqual(len(rows), 2)
		self.assertEqual({r.customer for r in rows}, {self.customer, other.name})
		self.assertEqual(flt(sum(r.grand_total for r in rows), 2), flt(doc.grand_total, 2))
		first = next(r for r in rows if r.customer == self.customer)
		self.assertEqual(flt(first.grand_total, 2), flt(doc.grand_total * 0.7, 2))
		self.assertTrue(all(r.docstatus == 1 for r in rows))
		self.assertEqual(frappe.db.get_value("Sales Invoice", first.name, "po_no"), "PO-9")
		doc.cancel()  # reversing the booking cancels the first invoice, which cancels its siblings
		self.assertEqual(frappe.db.count("Sales Invoice", {"rental_booking": doc.name, "docstatus": 1}), 0)

	def test_single_payer_booking_is_unchanged(self):
		doc = self.booking(taxes=True)
		invoicing.run_due_invoices(nowdate())
		rows = split_billing.invoices(doc.name)
		self.assertEqual(len(rows), 1)
		self.assertFalse(rows[0].rental_payer_group)

	def test_set_payers_until_invoiced(self):
		other = make_customer()
		doc = self.booking(taxes=False)
		rows = [
			{"customer": self.customer, "share_percent": 40, "reference": " PO-1 "},
			{"customer": other, "share_percent": 60},
		]
		out = split_billing.set_payers(doc.name, rows)
		self.assertEqual(
			[(r.customer, r.share_percent, r.reference) for r in out],
			[(self.customer, 40, "PO-1"), (other, 60, None)],
		)
		with self.assertRaises(frappe.ValidationError):
			split_billing.set_payers(doc.name, rows[:1])  # one payer is not a split
		with self.assertRaises(frappe.ValidationError):
			split_billing.set_payers(
				doc.name,
				[{"customer": other, "share_percent": 50}, {"customer": self.customer, "share_percent": 40}],
			)
		self.assertEqual(split_billing.set_payers(doc.name, []), [])  # empty: back to the customer alone
		split_billing.set_payers(doc.name, rows)
		invoicing.run_due_invoices(nowdate())
		with self.assertRaises(frappe.ValidationError):
			split_billing.set_payers(doc.name, [])
