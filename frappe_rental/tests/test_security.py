"""Security review (R073): every whitelisted method checks permission, nothing is open to guests, inputs are
validated and merge fields cannot inject markup."""

import ast
from pathlib import Path

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental import api
from frappe_rental.rental.doctype.rental_order.rental_order import book
from frappe_rental.services.contracts import terms
from frappe_rental.tests.order_fixtures import OrderCase

GUARDS = ("check_permission", "has_permission", "_read", "_order", "require_roles", "require_signed_in")


def whitelisted_functions():
	root = Path(frappe.get_app_path("frappe_rental"))
	for path in root.rglob("*.py"):
		if "tests" in path.parts:
			continue
		tree = ast.parse(path.read_text(encoding="utf-8"))
		for node in ast.walk(tree):
			if not isinstance(node, ast.FunctionDef):
				continue
			for deco in node.decorator_list:
				text = ast.unparse(deco)
				if "whitelist" in text:
					yield path.relative_to(root), node, text


class TestEndpointGuards(FrappeTestCase):
	def test_every_whitelisted_method_checks_permission(self):
		found = list(whitelisted_functions())
		self.assertGreater(len(found), 20)
		unguarded = [
			f"{path}:{node.name}"
			for path, node, _ in found
			if not any(
				isinstance(n, ast.Call)
				and (getattr(n.func, "attr", None) or getattr(n.func, "id", None)) in GUARDS
				for n in ast.walk(node)
			)
		]
		self.assertEqual(unguarded, [])

	def test_no_endpoint_is_open_to_guests(self):
		open_ones = [f"{p}:{n.name}" for p, n, text in whitelisted_functions() if "allow_guest" in text]
		self.assertEqual(open_ones, [])


class TestApiInput(OrderCase):
	def test_cancelled_by_is_validated(self):
		rtype = self.make_type()
		item, _units = self.make_item(rtype, self.make_card())
		made = book(
			self.customer,
			rtype,
			"2031-05-01 09:00:00",
			"2031-05-03 09:00:00",
			rental_item=item,
			mode="confirm",
		)
		for call in (
			lambda n, by: frappe.get_doc("Rental Order", n).cancellation_preview(by),
			lambda n, by: frappe.get_doc("Rental Order", n).cancel_order(by),
		):
			with self.assertRaises(frappe.ValidationError):
				call(made["name"], "nobody")

	def test_search_link_only_serves_listed_doctypes(self):
		with self.assertRaises(frappe.PermissionError):
			api.search_link("User", "admin")


class TestTermsEscaping(FrappeTestCase):
	def test_merge_fields_are_escaped(self):
		ctx = terms._escaped({"customer": {"name": "<script>alert(1)</script>"}, "n": 3})
		html = frappe.render_template("Dear {{ customer.name }} ({{ n }})", ctx)
		self.assertNotIn("<script>", html)
		self.assertIn("&lt;script&gt;", html)
