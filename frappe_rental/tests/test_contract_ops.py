"""Contract operations batch Q: F232 approvals, F233 SLA credit, F234 payouts, F236 sites, F237 clause
versions, F238 bulk generation, F051 escalation, F248 overdue risk."""

from unittest import mock

import frappe
from frappe.utils import flt

from frappe_rental.api import contract_ops as api
from frappe_rental.services.billing import overdue_risk, provider_payouts
from frappe_rental.services.contracts import amendment_requests, clause_versions, contract_bulk, contracts
from frappe_rental.services.core import credit
from frappe_rental.services.operations import escalation, sla, visits
from frappe_rental.tests import test_calloff as t43
from frappe_rental.tests import test_provider as t45
from frappe_rental.tests.test_contracts import make_contract, make_template
from frappe_rental.tests.test_staff_alerts import staff_user
from frappe_rental.tests.utils import make_customer

PLAN = [{"frequency": "Monthly", "period_amount": 1000}]


def active(**kw):
	doc = make_contract(**kw)
	contracts.send_for_signature(doc)
	contracts.activate(doc, "Jane")
	doc.reload()
	return doc


class TestContractOps(t43.TestCalloff):
	_unit = t45.TestProvider.__dict__["_unit"]
	provider_unit = t45.TestProvider.__dict__["provider_unit"]

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		t45.make_hourly_fixtures(cls.company)

	def tearDown(self):
		frappe.set_user("Administrator")

	# F232
	def test_amendment_needs_a_second_approver(self):
		doc = active()
		agent, manager = staff_user("Rental Agent"), staff_user("Rental Manager")
		frappe.set_user(agent)
		name = api.request_amendment(doc.name, "Longer notice", {"notice_period_days": 45})["name"]
		with self.assertRaises(frappe.PermissionError):
			api.decide_amendment(name, 1)  # an agent cannot approve
		with self.assertRaises(frappe.ValidationError):
			api.request_amendment(doc.name, "x", {"no_such_field": 1})
		self.assertEqual([r.name for r in api.amendment_requests_for(doc.name, 1)], [name])
		frappe.set_user(manager)
		with self.assertRaises(frappe.ValidationError):
			api.decide_amendment(name, 0)  # rejection needs a note
		self.assertEqual(api.decide_amendment(name, 1)["status"], "Approved")
		with self.assertRaises(frappe.ValidationError):
			api.decide_amendment(name, 1)
		frappe.set_user("Administrator")
		doc.reload()
		self.assertEqual(doc.notice_period_days, 45)
		self.assertEqual(len(doc.amendments), 1)
		self.assertTrue(frappe.db.exists("Rental Event Log", {"event": "amendment_decided"}))

	def test_requester_cannot_approve_own_and_reject_keeps_terms(self):
		doc = active()
		manager = staff_user("Rental Manager")
		frappe.set_user(manager)
		name = amendment_requests.request(doc.name, "Cut notice", {"notice_period_days": 5})
		with self.assertRaises(frappe.PermissionError):
			amendment_requests.decide(name, True)
		frappe.set_user("Administrator")
		amendment_requests.decide(name, False, "No")
		doc.reload()
		self.assertNotEqual(doc.notice_period_days, 5)
		self.assertEqual(frappe.db.get_value("Rental Amendment Request", name, "status"), "Rejected")

	# F237
	def test_clause_versions_and_compare(self):
		clause = frappe.get_doc(
			{"doctype": "Rental Clause", "title": "Use", "body": "<p>Keep it clean</p><p>No pets</p>"}
		).insert()
		self.assertEqual(clause.version, 1)
		clause.body = "<p>Keep it clean</p><p>Pets allowed</p>"
		clause.save()
		clause.title = "Use of unit"
		clause.save()
		self.assertEqual([v.version for v in clause_versions.versions(clause.name)], [3, 2, 1])
		out = api.clause_compare(clause.name, 1, 2)
		self.assertTrue(out["changed"])
		self.assertEqual(
			[(d["op"], d["text"]) for d in out["diff"]],
			[("same", "Keep it clean"), ("remove", "No pets"), ("add", "Pets allowed")],
		)
		self.assertFalse(clause_versions.compare(clause.name, 2, 3)["changed"])
		self.assertTrue(clause_versions.compare(clause.name, 2, 3)["title_changed"])
		with self.assertRaises(frappe.ValidationError):
			clause_versions.compare(clause.name, 1, 9)
		clause.save()  # no change, no new version
		self.assertEqual(clause.version, 3)

	# F238
	def test_bulk_generation_is_safe_to_rerun(self):
		template = make_template()
		customers = [make_customer(), make_customer()]
		out = contract_bulk.generate(
			template, customers + ["No Such Customer"], "2027-01-01", "2027-12-31", {"notice_period_days": 20}
		)
		self.assertEqual([c["customer"] for c in out["created"]], customers)
		self.assertEqual(len(out["errors"]), 1)
		doc = frappe.get_doc("Rental Contract", out["created"][0]["contract"])
		self.assertEqual((doc.status, doc.notice_period_days), ("Draft", 20))
		again = contract_bulk.generate(template, customers, "2027-01-01", "2027-12-31")
		self.assertEqual((len(again["created"]), len(again["skipped"])), (0, 2))
		sent = contract_bulk.generate(template, [make_customer()], "2027-02-01", "2027-12-31", send=True)
		self.assertEqual(
			frappe.db.get_value("Rental Contract", sent["created"][0]["contract"], "status"),
			"Awaiting Signature",
		)
		with self.assertRaises(frappe.ValidationError):
			contract_bulk.generate(template, customers, "2027-01-01", values={"status": "Active"})
		with self.assertRaises(frappe.ValidationError):
			contract_bulk.generate(template, [], "2027-01-01")

	# F051
	def test_rent_escalation_once_per_date(self):
		doc = active(billing_plan=PLAN)
		pre = escalation.preview(doc, 3, "2026-06-01")
		self.assertEqual(pre["changes"][0]["proposed"], 1030)
		self.assertIn("3", pre["letter"])
		self.assertEqual(flt(doc.billing_plan[0].period_amount), 1000)  # preview changes nothing
		self.assertTrue(escalation.apply(doc, 3, "2026-06-01")["applied"])
		doc.reload()
		self.assertEqual(flt(doc.billing_plan[0].period_amount), 1030)
		self.assertEqual(flt(doc.indexation_percent), 3)
		self.assertFalse(escalation.apply(doc, 3, "2026-06-01")["applied"])
		doc.reload()
		self.assertEqual(flt(doc.billing_plan[0].period_amount), 1030)
		for bad in (0, 500):
			with self.assertRaises(frappe.ValidationError):
				escalation.preview(doc, bad, "2026-06-01")
		with self.assertRaises(frappe.ValidationError):
			escalation.preview(make_contract(billing_plan=PLAN), 3, "2026-06-01")  # still a draft

	# F233
	def test_sla_credit_for_missed_visit(self):
		doc = active(
			billing_plan=PLAN, visit_frequency="Quarterly", sla_resolution_hours=24, sla_credit_percent=10
		)
		visit = visits.request_service(doc, "Leak", now="2026-03-01 08:00")
		doc.reload()
		visits.complete(doc, visit, on="2026-03-05 08:00")  # four days late
		out = sla.report(doc.name)
		self.assertEqual((out["requests"], out["breached"], out["met_percent"]), (1, 1, 0.0))
		self.assertEqual(out["credit_per_breach"], 100)
		self.assertEqual(api.apply_sla_credits(doc.name), {"credited": 1, "amount": 100.0})
		self.assertEqual(api.apply_sla_credits(doc.name), {"credited": 0, "amount": 0.0})
		self.assertEqual(credit.balance(doc.customer), 100)
		self.assertEqual(sla.report(doc.name)["credited"], 1)
		self.assertEqual(sla.apply_credits(active().name), {"credited": 0, "amount": 0.0})

	# F236
	def test_multi_site_visit_plans(self):
		a, b = self.unit(), self.unit()
		doc = self.active(
			[
				{"allocation_type": "Specific unit", "rental_unit": a, "site": "North"},
				{"allocation_type": "Specific unit", "rental_unit": b, "site": "South"},
			],
			visit_frequency="Quarterly",
		)
		self.assertEqual(sorted({(v.site, 1) for v in doc.visits}), [("North", 1), ("South", 1)])
		sites = api.site_schedule(doc.name)
		self.assertEqual([s["site"] for s in sites], ["North", "South"])
		self.assertEqual({len(s["visits"]) for s in sites}, {4})
		self.assertEqual(visits.generate(doc), 0)  # running twice adds nothing

	# F234
	def test_provider_payout_statement(self):
		unit = self.provider_unit()
		frappe.db.set_value("Rental Unit", unit, "commission_percent", 20)
		lines = [
			{"booking": "B1", "customer": "C", "date": "2026-03-02", "amount": 100.0},
			{"booking": "B2", "customer": "C", "date": "2026-03-03", "amount": 50.0},
		]
		with mock.patch.object(provider_payouts, "_lines", return_value=lines):
			out = provider_payouts.statement(unit, "2026-03-01", "2026-03-31")
			self.assertEqual((out["gross"], out["commission"], out["net"]), (150.0, 30.0, 120.0))
			name = api.create_payout(unit, "2026-03-01", "2026-03-31")["name"]
			self.assertEqual(api.create_payout(unit, "2026-03-01", "2026-03-31")["name"], name)
			api.mark_payout_paid(name, "2026-04-02")
			api.create_payout(unit, "2026-03-01", "2026-03-31", 50)  # a Paid payout stays as it was
		self.assertEqual(flt(frappe.db.get_value("Rental Provider Payout", name, "net")), 120)
		self.assertEqual(frappe.db.get_value("Rental Provider Payout", name, "status"), "Paid")
		self.assertEqual(provider_payouts.statement(unit, "2026-03-01", "2026-03-31")["gross"], 0)
		with self.assertRaises(frappe.ValidationError):
			provider_payouts.statement(self.unit(), "2026-03-01", "2026-03-31")  # not a provider
		with self.assertRaises(frappe.ValidationError):
			provider_payouts.statement(unit, "2026-03-31", "2026-03-01")

	# F248
	def test_overdue_risk_score(self):
		self.assertEqual(
			[overdue_risk.level(s) for s in (0, 24, 25, 59, 60)], ["Low", "Low", "Medium", "Medium", "High"]
		)
		customer = make_customer()
		self.assertEqual(api.overdue_risk_for(customer)["score"], 0)
		open_rows = [
			frappe._dict(name="I1", due_date="2026-01-01", outstanding_amount=100),
			frappe._dict(name="I2", due_date="2026-02-01", outstanding_amount=50),
		]
		paid = [
			frappe._dict(reference_name="I0", due_date="2025-12-01", posting_date="2025-12-20"),
			frappe._dict(reference_name="I9", due_date="2025-11-01", posting_date="2025-11-01"),
		]
		with (
			mock.patch.object(overdue_risk.frappe, "get_all", return_value=open_rows),
			mock.patch.object(overdue_risk.frappe.db, "sql", return_value=paid),
		):
			out = overdue_risk.score(customer, "2026-02-11")
		self.assertEqual(
			(out["open_overdue"], out["overdue_amount"], out["oldest_days_overdue"]), (2, 150.0, 41)
		)
		self.assertEqual(out["score"], 50 + 30 + 10)  # 2 invoices, oldest capped at 30, half paid late
		self.assertEqual(out["level"], "High")
