"""OpenAPI document and API contract tests (F149, F208).

The spec is built from the v1 code, so the contract test calls every operation in the spec with sample
arguments through the real key check and validates each answer against the response schema in the spec.
A new v1 function without a sample here, or an answer that no longer matches its schema, fails.
"""

import ast
import json
import pathlib
import re
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import random_string

from frappe_rental.api import v1
from frappe_rental.compat.erpnext import ensure_setup_complete
from frappe_rental.services.setup import api_keys, openapi
from frappe_rental.services.setup.api_gateway import REGISTRY
from frappe_rental.services.setup.setup import create_defaults
from frappe_rental.tests.utils import make_customer

V1_FILE = pathlib.Path(v1.__file__)


def validate(schema: dict, value, path: str = "$") -> list[str]:
	"""A small JSON Schema checker for the subset the spec uses (type, properties, required, items, pattern)."""
	errors = []
	if "anyOf" in schema:
		attempts = [validate(s, value, path) for s in schema["anyOf"]]
		return [] if any(not a for a in attempts) else [f"{path}: matches none of anyOf"]
	kinds = schema.get("type")
	kinds = [kinds] if isinstance(kinds, str) else (kinds or [])
	checks = {
		"null": lambda v: v is None,
		"string": lambda v: isinstance(v, str),
		"integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
		"number": lambda v: isinstance(v, int | float) and not isinstance(v, bool),
		"boolean": lambda v: isinstance(v, bool | int) and v in (0, 1, True, False),
		"array": lambda v: isinstance(v, list),
		"object": lambda v: isinstance(v, dict),
	}
	if kinds and not any(checks[k](value) for k in kinds):
		return [f"{path}: {value!r} is not {kinds}"]
	if value is None:
		return errors
	if isinstance(value, str) and "pattern" in schema and not re.match(schema["pattern"], str(value)):
		errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
	if isinstance(value, dict):
		for key in schema.get("required", []):
			if key not in value:
				errors.append(f"{path}: missing {key}")
		for key, sub in (schema.get("properties") or {}).items():
			if key in value:
				errors += validate(sub, value[key], f"{path}.{key}")
	if isinstance(value, list) and "items" in schema:
		for i, row in enumerate(value):
			errors += validate(schema["items"], row, f"{path}[{i}]")
	return errors


def make(doctype, key, name, **kw):
	if not frappe.db.exists(doctype, name):
		frappe.get_doc({"doctype": doctype, key: name, **kw}).insert()
	return name


class TestOpenApi(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = ensure_setup_complete()
		create_defaults()
		cur = frappe.db.get_value("Company", company, "default_currency")
		make(
			"Rental Rate Card",
			"card_name",
			"T149 Card",
			currency=cur,
			rates=[{"time_unit": "Hour", "rate": 10}],
		)
		make("Rental Type", "type_name", "T149 Type", mode="Resource", time_unit="Hour")
		loc = make("Rental Location", "location_name", "T149 Loc", company=company)
		cls.item = frappe.get_doc(
			{
				"doctype": "Rental Item",
				"item_name": f"T149 {random_string(6)}",
				"rental_type": "T149 Type",
				"rate_card": "T149 Card",
				"location": loc,
				"is_published": 1,
			}
		).insert()
		frappe.get_doc(
			{
				"doctype": "Rental Unit",
				"unit_name": f"T149 U {random_string(5)}",
				"rental_item": cls.item.name,
			}
		).insert()
		cls.customer = make_customer()

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental API Usage")
		frappe.db.delete("Rental API Key")
		self.token = api_keys.create("T149", "Administrator", ", ".join(api_keys.SCOPES))["token"]

	def tearDown(self):
		frappe.db.delete("Rental API Usage")
		frappe.db.delete("Rental API Key")
		frappe.db.commit()

	def samples(self) -> dict:
		return {
			"catalogue": {},
			"availability": {
				"from_datetime": "2101-03-01 10:00:00",
				"to_datetime": "2101-03-02 10:00:00",
				"rental_type": "T149 Type",
			},
			"bookings": {"page_length": 5},
			"booking": {"name": self.created["name"]},
			"create_booking": {
				"customer": self.customer,
				"rental_type": "T149 Type",
				"from_datetime": "2101-04-01 10:00:00",
				"to_datetime": "2101-04-02 10:00:00",
				"items": [{"rental_item": self.item.name, "qty": 1}],
				"hold": 1,
			},
			"usage": {},
		}

	def call(self, op, **kw):
		frappe.set_user("Guest")
		try:
			header = lambda key, default=None: self.token if key == api_keys.HEADER else default  # noqa: E731
			with patch("frappe.get_request_header", header):
				return getattr(v1, op)(**kw)
		finally:
			frappe.set_user("Administrator")

	# F149 -----------------------------------------------------------------------------------------------

	def test_committed_files_match_the_code(self):
		spec_text, client_text = openapi.render()
		self.assertEqual(openapi.SPEC_PATH.read_text(), spec_text, "run scripts/gen_openapi.py")
		self.assertEqual(openapi.CLIENT_PATH.read_text(), client_text, "run scripts/gen_openapi.py")

	def test_every_whitelisted_v1_method_is_in_the_spec_with_the_same_verbs(self):
		whitelisted = {}
		for node in ast.parse(V1_FILE.read_text()).body:
			if isinstance(node, ast.FunctionDef):
				for dec in node.decorator_list:
					if isinstance(dec, ast.Call) and ast.unparse(dec.func).endswith("whitelist"):
						methods = next(k for k in dec.keywords if k.arg == "methods")
						whitelisted[node.name] = ast.literal_eval(methods.value)
		spec = openapi.build()
		documented = {
			op["operationId"]: [verb.upper()] for item in spec["paths"].values() for verb, op in item.items()
		}
		self.assertEqual(whitelisted, documented)

	def test_spec_describes_the_key_header_scopes_and_errors(self):
		spec = openapi.build()
		self.assertEqual(spec["openapi"], "3.1.0")
		self.assertEqual(spec["components"]["securitySchemes"]["ApiKey"]["name"], api_keys.HEADER)
		for name, op in REGISTRY.items():
			item = spec["paths"][openapi.PREFIX + name][op["methods"][0].lower()]
			self.assertEqual(item["x-scope"], op["scope"])
			self.assertEqual(set(item["responses"]), {"200", "401", "403", "429"})
		create = spec["paths"][openapi.PREFIX + "create_booking"]["post"]
		self.assertIn("Idempotency-Key", [p["name"] for p in create["parameters"]])
		self.assertEqual(
			set(create["requestBody"]["content"]["application/json"]["schema"]["required"]),
			{"customer", "rental_type", "from_datetime", "to_datetime", "items"},
		)

	def test_typescript_client_has_a_method_per_operation(self):
		text = openapi.build_client()
		for name in REGISTRY:
			self.assertIn(f"  {name}(", text)
		self.assertIn("X-Rental-Api-Key", text)

	def test_schema_helpers(self):
		sch = openapi.schema(a="string", b="integer?")
		self.assertEqual(sch["required"], ["a"])
		self.assertEqual(sch["properties"]["b"]["type"], ["integer", "null"])

	# F208 -----------------------------------------------------------------------------------------------

	def test_every_operation_answers_inside_its_schema(self):
		self.created = self.call("create_booking", **{**self.samples_for_create()})
		samples = self.samples()
		spec = openapi.build()
		seen = set()
		for item in spec["paths"].values():
			for op in item.values():
				name = op["operationId"]
				if name == "openapi_spec":
					continue
				self.assertIn(name, samples, f"add a sample for {name} to test_openapi.samples")
				answer = json.loads(
					frappe.as_json(self.call(name, **samples[name]))
				)  # as the HTTP layer sends it
				schema = op["responses"]["200"]["content"]["application/json"]["schema"]["properties"][
					"message"
				]
				self.assertEqual(validate(schema, answer), [], name)
				seen.add(name)
		self.assertEqual(seen, set(REGISTRY))

	def samples_for_create(self) -> dict:
		return {
			"customer": self.customer,
			"rental_type": "T149 Type",
			"from_datetime": "2101-05-01 10:00:00",
			"to_datetime": "2101-05-02 10:00:00",
			"items": [{"rental_item": self.item.name}],
		}

	def test_availability_finds_the_unit_and_create_blocks_it(self):
		args = {
			"from_datetime": "2101-06-01 10:00:00",
			"to_datetime": "2101-06-02 10:00:00",
			"rental_item": self.item.name,
		}
		self.assertEqual(len(self.call("availability", **args)), 1)
		made = self.call(
			"create_booking",
			customer=self.customer,
			rental_type="T149 Type",
			from_datetime=args["from_datetime"],
			to_datetime=args["to_datetime"],
			items=[{"rental_item": self.item.name}],
			hold=1,
		)
		self.assertEqual(made["status"], "Hold")
		self.assertEqual(self.call("availability", **args), [])
		self.assertEqual(self.call("booking", name=made["name"])["lines"][0]["rental_item"], self.item.name)

	def test_error_contract_without_and_with_the_wrong_scope(self):
		self.token = None
		with self.assertRaises(frappe.AuthenticationError):
			self.call("bookings")
		self.token = api_keys.create("T read", "Administrator", "catalogue:read")["token"]
		with self.assertRaises(frappe.PermissionError):
			self.call("bookings")

	def test_openapi_endpoint_needs_no_key_and_validates_itself(self):
		frappe.set_user("Guest")
		try:
			spec = v1.openapi_spec()
		finally:
			frappe.set_user("Administrator")
		self.assertIn(openapi.PREFIX + "availability", spec["paths"])

	def test_validator_catches_a_wrong_answer(self):
		sch = openapi.schema(name="string", n="integer?")
		self.assertEqual(validate(sch, {"name": "x", "n": None}), [])
		self.assertTrue(validate(sch, {"n": 1}))
		self.assertTrue(validate(sch, {"name": 5}))
		self.assertTrue(validate(openapi.schema(d="datetime"), {"d": "yesterday"}))
