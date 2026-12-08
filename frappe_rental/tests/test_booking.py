import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.api.booking import quote as api_quote
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.core import booking as svc
from frappe_rental.services.core import demand_pricing, discount_rules, lifecycle
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests.utils import make_customer


def get_or_make(doctype, name, **values):
	key = frappe.get_meta(doctype).autoname.split(":")[-1]
	if not frappe.db.exists(doctype, name):
		frappe.get_doc({"doctype": doctype, key: name, **values}).insert()
	return name


class TestRentalBooking(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = ensure_setup_complete()
		create_defaults()
		currency = frappe.db.get_value("Company", cls.company, "default_currency")
		get_or_make("Rental Charge", "T12 Cleaning", amount=20)
		get_or_make(
			"Rental Rate Card",
			"T12 Card",
			currency=currency,
			rates=[
				{"time_unit": "Day", "rate": 100, "max_units": 7},
				{"time_unit": "Day", "rate": 80, "min_units": 7},
			],
			charges=[{"charge": "T12 Cleaning"}],
		)
		get_or_make("Rental Deposit Rule", "T12 Deposit", percent=10)
		get_or_make(
			"Rental Type",
			"T12 Device",
			mode="Resource",
			time_unit="Day",
			min_duration=1,
			max_duration=30,
			deposit_rule="T12 Deposit",
		)
		get_or_make(
			"Rental Type", "T12 Tent", mode="Resource", time_unit="Night", identification_mode="Pooled"
		)
		cls.item = (
			frappe.get_doc(
				{
					"doctype": "Rental Item",
					"item_name": "T12 Camera",
					"rental_type": "T12 Device",
					"rate_card": "T12 Card",
				}
			)
			.insert()
			.name
		)
		cls.other_item = (
			frappe.get_doc(
				{
					"doctype": "Rental Item",
					"item_name": "T12 Lens",
					"rental_type": "T12 Device",
					"rate_card": "T12 Card",
				}
			)
			.insert()
			.name
		)
		cls.tent = (
			frappe.get_doc(
				{
					"doctype": "Rental Item",
					"item_name": "T12 Tent",
					"rental_type": "T12 Tent",
					"rate_card": "T12 Card",
				}
			)
			.insert()
			.name
		)
		cls.unit = (
			frappe.get_doc({"doctype": "Rental Unit", "unit_name": "T12 Cam 1", "rental_item": cls.item})
			.insert()
			.name
		)
		cls.customer = make_customer()

	def booking(self, lines=None, **kw):
		values = {
			"doctype": "Rental Booking",
			"customer": self.customer,
			"rental_type": "T12 Device",
			"from_datetime": "2026-03-02 10:00:00",
			"to_datetime": "2026-03-05 10:00:00",
			"lines": lines or [{"rental_item": self.item, "rental_unit": self.unit}],
			**kw,
		}
		return frappe.get_doc(values)

	def test_draft_prices_lines_charges_deposit(self):
		doc = self.booking().insert()
		self.assertEqual(doc.status, "Draft")
		self.assertEqual(doc.company, self.company)
		line = doc.lines[0]
		self.assertEqual((line.time_unit, line.units, line.rate, line.amount), ("Day", 3, 100, 300))
		self.assertIn("row 1", line.applied_rule)
		self.assertEqual([(c.charge, c.amount) for c in doc.charges], [("T12 Cleaning", 20)])
		self.assertEqual((doc.net_total, doc.grand_total), (320, 320))
		self.assertEqual(doc.deposit_required, 32)

	def test_customer_preferences_carry_to_bookings(self):
		frappe.db.set_value("Customer", self.customer, "rental_preferences", "Quiet floor")
		self.addCleanup(frappe.db.set_value, "Customer", self.customer, "rental_preferences", None)
		doc = self.booking().insert()
		self.assertEqual(doc.preferences, "Quiet floor")
		doc.preferences = "Quiet floor, late arrival"
		frappe.db.set_value("Customer", self.customer, "rental_preferences", "Accessible room")
		doc.save()
		self.assertEqual(doc.preferences, "Quiet floor, late arrival")  # edits are kept
		self.assertEqual(self.booking(preferences="Ground floor").insert().preferences, "Ground floor")

	def test_turnover_days(self):
		rtype = frappe.get_doc("Rental Type", "T12 Device")
		self.addCleanup(self._set_turnover, "", "")
		with self.assertRaises(frappe.ValidationError):
			self._set_turnover("Funday", "")
		self._set_turnover("Mon", "Thu")  # 2026-03-02 is a Monday, 03-05 a Thursday
		self.assertEqual(self.booking().insert().status, "Draft")
		self._set_turnover("Sat,Sun", "")
		with self.assertRaises(frappe.ValidationError):
			self.booking().insert()
		self._set_turnover("Mon", "Fri")
		with self.assertRaises(frappe.ValidationError):
			self.booking().insert()
		self.assertTrue(rtype.name)

	def _set_stay_rules(self, rows):
		rtype = frappe.get_doc("Rental Type", "T12 Device")
		rtype.set("stay_rules", rows)
		rtype.save()

	def test_stay_rules_by_season_and_weekday(self):
		self.addCleanup(self._set_stay_rules, [])
		with self.assertRaises(frappe.ValidationError):
			self._set_stay_rules([{"min_days": 5, "max_days": 2}])
		# the default booking is 3 days from Monday 2026-03-02
		self._set_stay_rules([{"min_days": 2, "max_days": 7}])
		self.assertEqual(self.booking().insert().status, "Draft")
		self._set_stay_rules([{"min_days": 4}])
		with self.assertRaises(frappe.ValidationError):
			self.booking().insert()
		self._set_stay_rules([{"from_date": "2026-07-01", "to_date": "2026-08-31", "min_days": 7}])
		self.assertEqual(self.booking().insert().status, "Draft")  # March is out of season
		self._set_stay_rules([{"arrival_day": "Mon", "max_days": 2}])
		with self.assertRaises(frappe.ValidationError):
			self.booking().insert()
		self._set_stay_rules([{"arrival_day": "Fri", "max_days": 2}])
		self.assertEqual(self.booking().insert().status, "Draft")  # Monday arrival is not a Friday

	def _set_turnover(self, arrival, departure):
		rtype = frappe.get_doc("Rental Type", "T12 Device")
		rtype.arrival_days, rtype.departure_days = arrival, departure
		rtype.save()

	def test_reprice_on_change_keeps_manual_charge(self):
		doc = self.booking().insert()
		doc.append("charges", {"description": "Delivery", "amount": 15, "is_manual": 1})
		doc.to_datetime = "2026-03-10 10:00:00"  # 8 days: tier rate 80
		doc.save()
		self.assertEqual(doc.lines[0].amount, 640)
		self.assertEqual(sorted(c.amount for c in doc.charges), [15, 20])
		self.assertEqual(doc.net_total, 675)
		doc.save()
		self.assertEqual(len(doc.charges), 2)  # idempotent

	def test_line_discount_and_tax(self):
		template = self._tax_template(10)
		doc = self.booking(
			[{"rental_item": self.item, "discount_pct": 50}], taxes_and_charges=template
		).insert()
		self.assertEqual(doc.lines[0].amount, 150)
		self.assertEqual(doc.net_total, 170)
		self.assertEqual(doc.total_taxes, 17)
		self.assertEqual(doc.grand_total, 187)

	def test_coupon_percent(self):
		rule = f"T12-PR-{random_string(5)}"
		frappe.get_doc(
			{
				"doctype": "Pricing Rule",
				"name": rule,
				"title": rule,
				"rate_or_discount": "Discount Percentage",
				"discount_percentage": 20,
				"disable": 0,
			}
		).db_insert()
		coupon = f"T12-CPN-{random_string(5)}"
		frappe.get_doc(
			{
				"doctype": "Coupon Code",
				"name": coupon,
				"coupon_name": coupon,
				"coupon_code": coupon,
				"pricing_rule": rule,
			}
		).db_insert()
		self.assertEqual(svc.coupon_discount_pct(coupon), 20)
		self.assertEqual(svc.coupon_discount_pct(None), 0)
		doc = self.booking(coupon_code=coupon).insert()
		self.assertEqual(doc.lines[0].amount, 240)

	def _promo(self, **kw):
		code = f"PROMO-{random_string(5)}"
		values = {"doctype": "Rental Promo Code", "code": code, "discount_type": "Percent", "value": 10}
		values.update(kw)
		frappe.get_doc(values).insert()
		return code

	def test_promo_percent_and_fixed(self):
		self.assertEqual(self.booking(promo_code=self._promo()).insert().lines[0].amount, 270)
		fixed = self._promo(discount_type="Fixed", value=60)
		self.assertEqual(self.booking(promo_code=fixed).insert().lines[0].amount, 240)
		huge = self._promo(discount_type="Fixed", value=100000)
		self.assertEqual(self.booking(promo_code=huge).insert().lines[0].amount, 0)

	def test_discount_rules_by_lead_time(self):
		def rule(**kw):
			values = {
				"doctype": "Rental Discount Rule",
				"title": f"R-{random_string(5)}",
				"days": 30,
				"percent": 10,
			}
			values.update(kw)
			return frappe.get_doc(values).insert()

		rule(kind="Early Bird", days=30, percent=10)
		rule(kind="Early Bird", days=60, percent=20)
		rule(kind="Last Minute", days=3, percent=15)
		rule(kind="Early Bird", days=1, percent=50, enabled=0)
		rule(kind="Early Bird", days=1, percent=50, rental_type="T12 Tent")
		best = discount_rules.best_percent
		today = "2026-06-01"
		self.assertEqual(best("T12 Device", "2026-06-02", today), 15)
		self.assertEqual(best("T12 Device", "2026-06-03", today), 15)
		self.assertEqual(best("T12 Device", "2026-06-05", today), 0)
		self.assertEqual(best("T12 Device", "2026-07-10", today), 10)
		self.assertEqual(best("T12 Device", "2026-09-01", today), 20)
		self.assertEqual(best("T12 Device", "2026-05-30", today), 0)
		with self.assertRaises(frappe.ValidationError):
			rule(percent=0)

		for long_stay in (
			rule(kind="Long Stay", days=7, percent=12),
			rule(kind="Long Stay", days=30, percent=25),
		):
			self.addCleanup(frappe.delete_doc, "Rental Discount Rule", long_stay.name, force=True)
		stay = discount_rules.best_percent
		self.assertEqual(stay("T12 Device", "2026-06-10", today, end="2026-06-16"), 0)
		self.assertEqual(stay("T12 Device", "2026-06-10", today, end="2026-06-17"), 12)
		self.assertEqual(stay("T12 Device", "2026-06-10", today, end="2026-07-10"), 25)

	def test_promo_rules(self):
		with self.assertRaises(frappe.ValidationError):
			self.booking(promo_code=self._promo(valid_to="2020-01-01")).insert()
		with self.assertRaises(frappe.ValidationError):
			self.booking(promo_code=self._promo(min_amount=100000)).insert()
		with self.assertRaises(frappe.ValidationError):
			self.booking(promo_code=self._promo(enabled=0)).insert()
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{"doctype": "Rental Promo Code", "code": "BAD", "discount_type": "Percent", "value": 150}
			).insert()
		once = self._promo(max_uses=1)
		self.booking(promo_code=once).insert()
		with self.assertRaises(frappe.ValidationError):
			self.booking(promo_code=once).insert()

	def test_type_rules(self):
		cases = {
			"end before start": dict(to_datetime="2026-03-01 10:00:00"),
			"below minimum duration": dict(to_datetime="2026-03-02 15:00:00"),
			"above maximum duration": dict(to_datetime="2026-05-02 10:00:00"),
			"item of another type": dict(lines=[{"rental_item": self.tent}]),
			"unit of another item": dict(lines=[{"rental_item": self.other_item, "rental_unit": self.unit}]),
			"qty not allowed": dict(lines=[{"rental_item": self.item, "qty": 2}]),
			"line outside period": dict(
				lines=[{"rental_item": self.item, "to_datetime": "2026-03-09 10:00:00"}]
			),
		}
		for name, kw in cases.items():
			lines = kw.pop("lines", None)
			with self.subTest(name), self.assertRaises(frappe.ValidationError):
				self.booking(lines, **kw).insert()

	def test_pooled_type_allows_qty_and_night_unit(self):
		doc = self.booking([{"rental_item": self.tent, "qty": 4}], rental_type="T12 Tent").insert()
		self.assertEqual(doc.lines[0].amount, 1200)

	def test_item_without_rate_card(self):
		bare = (
			frappe.get_doc({"doctype": "Rental Item", "item_name": "T12 Bare", "rental_type": "T12 Device"})
			.insert()
			.name
		)
		with self.assertRaises(frappe.ValidationError):
			self.booking([{"rental_item": bare}]).insert()

	def test_api_quote_does_not_save(self):
		before = frappe.db.count("Rental Booking")
		data = self.booking().as_dict()
		result = api_quote(frappe.as_json(data))
		self.assertEqual(result["grand_total"], 320)
		self.assertEqual(result["lines"][0]["units"], 3)
		self.assertEqual(frappe.db.count("Rental Booking"), before)
		with self.assertRaises(frappe.ValidationError):
			api_quote({"customer": self.customer})
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				api_quote(data)
		finally:
			frappe.set_user("Administrator")

	def test_submit(self):
		doc = self.booking().insert()
		lifecycle.place_hold(doc)  # Rental Types use the hold step by default
		doc.submit()
		self.assertEqual(doc.docstatus, 1)

	def test_tax_rules_exempt_replace_and_priority(self):
		from frappe_rental.api import pricing_rules as api

		template = self._tax_template(10)
		tourist = self._tax_template(15)
		group = frappe.db.get_value("Customer", self.customer, "customer_group")
		frappe.db.delete("Rental Tax Rule")
		self.addCleanup(frappe.db.delete, "Rental Tax Rule")
		self.assertEqual(self.booking(taxes_and_charges=template).insert().total_taxes, 32)
		# A customer group that is VAT exempt gets no template, whatever the type default is.
		api.save_tax_rule("T30 exempt group", "Exempt", customer_group=group)
		doc = self.booking(taxes_and_charges=template).insert()
		self.assertEqual((doc.taxes_and_charges, doc.total_taxes), (None, 0))
		doc.save()
		self.assertEqual(doc.total_taxes, 0)  # stays exempt on later saves
		# A customer rule beats the group rule; a higher priority beats a more specific one.
		api.save_tax_rule("T30 tourist", "Use template", tax_template=tourist, customer=self.customer)
		self.assertEqual(self.booking().insert().taxes_and_charges, tourist)
		api.save_tax_rule("T30 override", "Exempt", customer_group=group, priority=5)
		self.assertIsNone(self.booking().insert().taxes_and_charges)
		# A template the user picked on an existing booking is left alone, and a disabled rule is ignored.
		frappe.db.set_value("Rental Tax Rule", "T30 override", "enabled", 0)
		doc = self.booking().insert()
		doc.taxes_and_charges = template
		doc.save()
		self.assertEqual(doc.taxes_and_charges, template)
		with self.assertRaises(frappe.ValidationError):
			api.save_tax_rule("T30 bad", "Maybe")
		with self.assertRaises(frappe.ValidationError):
			api.save_tax_rule(" ", "Exempt")

	def test_occupancy_markup_and_rate_agreement(self):
		from frappe_rental.api import demand_pricing as api

		self.addCleanup(frappe.db.delete, "Rental Occupancy Rule")
		self.addCleanup(frappe.db.delete, "Rental Rate Agreement")
		dates = {"from_datetime": "2026-09-07 10:00:00", "to_datetime": "2026-09-10 10:00:00"}
		self.assertEqual(self.booking(**dates).insert().net_total, 320)  # no rules: the card price
		api.save_occupancy_rule("U23 busy", 50, 10, rental_type="T12 Device")
		self.assertEqual(self.booking(**dates).insert().net_total, 320)  # the only unit is still free
		held = self.booking(**dates).insert()
		lifecycle.place_hold(held)
		self.assertEqual(
			demand_pricing.occupancy_pct(
				"T12 Device", **{"start": held.from_datetime, "end": held.to_datetime}
			),
			100,
		)
		other = self.booking(**{"from_datetime": "2026-09-08 10:00:00", "to_datetime": "2026-09-09 10:00:00"})
		other.lines[0].rental_unit = None
		priced = other.insert()
		self.assertEqual(priced.lines[0].amount, 110)  # 100 + 10% demand mark-up
		self.assertIn("demand +10%", priced.lines[0].applied_rule)
		self.assertEqual(demand_pricing.markup_pct("T12 Tent", held.from_datetime, held.to_datetime), 0)
		lifecycle.cancel(held)
		# agreements: by customer group or customer, dated, best one wins, never stacked
		group = frappe.db.get_value("Customer", self.customer, "customer_group")
		api.save_agreement(
			"U26 group", 10, customer_group=group, valid_from="2026-10-01", valid_to="2026-10-31"
		)
		api.save_agreement("U26 own", 20, customer=self.customer, rental_type="T12 Device")
		oct_dates = {"from_datetime": "2026-10-05 10:00:00", "to_datetime": "2026-10-08 10:00:00"}
		self.assertEqual(demand_pricing.agreement_pct(self.customer, "T12 Device", "2026-10-05"), 20)
		self.assertEqual(demand_pricing.agreement_pct(self.customer, "T12 Tent", "2026-10-05"), 10)
		self.assertEqual(demand_pricing.agreement_pct(self.customer, "T12 Tent", "2026-11-05"), 0)
		self.assertEqual(self.booking(**oct_dates).insert().lines[0].amount, 240)  # 300 less 20%
		api.toggle_demand_rule("agreement", "U26 own", 0)
		self.assertEqual(self.booking(**oct_dates).insert().lines[0].amount, 270)
		self.assertAlmostEqual(demand_pricing.combine(10, 5), 14.5)
		for bad in (
			lambda: api.save_occupancy_rule("U23 bad", 120, 5),
			lambda: api.save_occupancy_rule("U23 zero", 50, 0),
			lambda: api.save_agreement("U26 nobody", 5),
			lambda: api.save_agreement("U26 big", 150, customer=self.customer),
			lambda: api.toggle_demand_rule("other", "x", 1),
		):
			with self.assertRaises(frappe.ValidationError):
				bad()

	def test_quote_currency_locks_the_rate(self):
		other = "EUR" if self.booking().insert().currency != "EUR" else "USD"
		frappe.get_doc(
			{
				"doctype": "Currency Exchange",
				"date": "2026-01-01",
				"from_currency": frappe.db.get_value("Company", self.company, "default_currency"),
				"to_currency": other,
				"exchange_rate": 0.5,
				"for_selling": 1,
				"for_buying": 1,
			}
		).insert(ignore_if_duplicate=True)
		doc = self.booking(quote_currency=other).insert()
		self.assertEqual(doc.exchange_rate, 0.5)
		self.assertEqual(doc.quoted_total, doc.grand_total * 0.5)
		frappe.db.set_value(
			"Currency Exchange", {"to_currency": other, "date": "2026-01-01"}, "exchange_rate", 0.9
		)
		doc.to_datetime = "2026-03-06 10:00:00"
		doc.save()
		self.assertEqual(doc.exchange_rate, 0.5)  # locked: the new rate is ignored
		self.assertEqual(doc.quoted_total, doc.grand_total * 0.5)
		quote = api_quote({**self.booking().as_dict(), "quote_currency": other})
		self.assertEqual(quote["quote_currency"], other)
		doc.quote_currency = None
		doc.save()
		self.assertEqual((doc.exchange_rate, doc.quoted_total), (0, 0))
		doc.quote_currency = other
		doc.save()
		self.assertEqual(doc.exchange_rate, 0.9)  # picking the currency again looks the rate up again
		self.assertEqual(self.booking(quote_currency=doc.currency).insert().quote_currency, None)

	def test_package_sets_price_and_lists_extras(self):
		from frappe_rental.api import pricing_rules as api

		frappe.db.delete("Rental Package")
		self.addCleanup(frappe.db.delete, "Rental Package")
		api.save_package(
			"T29 Weekend", "T12 Device", 250, "Camera and cleaning", [{"charge": "T12 Cleaning", "qty": 2}]
		)
		self.assertEqual(
			api.package_list("T12 Device")["rows"][0]["extras"], [{"charge": "T12 Cleaning", "qty": 2}]
		)
		two = [{"rental_item": self.item, "rental_unit": self.unit}, {"rental_item": self.other_item}]
		doc = self.booking(two, rental_package="T29 Weekend").insert()
		self.assertEqual(sum(line.amount for line in doc.lines), 250)  # 600 at rate card prices
		self.assertEqual(round(sum(line.discount_amount for line in doc.lines)), 350)
		self.assertEqual(
			sorted((c.charge, c.amount) for c in doc.charges),
			[("T12 Cleaning", 0), ("T12 Cleaning", 20), ("T12 Cleaning", 20)],
		)
		self.assertEqual(doc.net_total, 290)
		doc.to_datetime = "2026-03-06 10:00:00"
		doc.save()
		self.assertEqual(doc.net_total, 290)  # the package price holds when the dates change
		with self.assertRaises(frappe.ValidationError):
			self.booking(rental_package="T29 Weekend", rental_type="T12 Tent").insert()
		api.toggle_package("T29 Weekend", 0)
		with self.assertRaises(frappe.ValidationError):
			self.booking(rental_package="T29 Weekend").insert()
		with self.assertRaises(frappe.ValidationError):
			api.save_package("T29 Free", "T12 Device", 0)

	def _tax_template(self, rate):
		title = f"T12 VAT {random_string(4)}"
		account = frappe.db.get_value(
			"Account", {"company": self.company, "account_type": "Tax", "is_group": 0}, "name"
		)
		if not account:
			# current v16 charts of accounts ship no Tax-type account: create one under Duties and Taxes
			parent = frappe.db.get_value(
				"Account",
				{"company": self.company, "account_name": "Duties and Taxes", "is_group": 1},
				"name",
			)
			if not parent:
				self.skipTest("no tax account")
			account = (
				frappe.get_doc(
					{
						"doctype": "Account",
						"account_name": f"T12 VAT {random_string(4)}",
						"parent_account": parent,
						"company": self.company,
						"account_type": "Tax",
					}
				)
				.insert()
				.name
			)
		return (
			frappe.get_doc(
				{
					"doctype": "Sales Taxes and Charges Template",
					"title": title,
					"company": self.company,
					"taxes": [
						{
							"charge_type": "On Net Total",
							"account_head": account,
							"rate": rate,
							"description": "VAT",
						}
					],
				}
			)
			.insert()
			.name
		)
