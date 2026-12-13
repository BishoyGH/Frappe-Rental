"""Security review guards (T38): which methods guests can call, and that they are rate limited."""

import ast
import pathlib

from frappe.tests.utils import FrappeTestCase

API = pathlib.Path(__file__).resolve().parent.parent / "api"

GUEST_METHODS = {
	"checkout.extras",
	"checkout.waiver_offer",
	"checkout.start",
	"public.items",
	"public.quote",
	"quote.view_by_token",
	"contract.verify_signed",
	"quote.respond_by_token",
	"public.calendar",
	"ical.feed",
	"health.check",
	"v1.openapi_spec",
	"v1.catalogue",
	"v1.availability",
	"v1.bookings",
	"v1.booking",
	"v1.create_booking",
	"v1.usage",
}


def _decorators(fn: ast.FunctionDef) -> dict[str, ast.Call | ast.expr]:
	return {
		ast.unparse(d.func if isinstance(d, ast.Call) else d).split(".")[-1]: d for d in fn.decorator_list
	}


def methods():
	for path in sorted(API.glob("*.py")):
		for node in ast.parse(path.read_text()).body:
			if isinstance(node, ast.FunctionDef):
				decs = _decorators(node)
				if "whitelist" in decs:
					yield f"{path.stem}.{node.name}", decs


class TestSecurity(FrappeTestCase):
	def test_only_listed_methods_allow_guests_and_all_are_rate_limited(self):
		guests = set()
		for name, decs in methods():
			call = decs["whitelist"]
			if isinstance(call, ast.Call) and any(k.arg == "allow_guest" for k in call.keywords):
				guests.add(name)
				self.assertIn("rate_limit", decs, f"{name} allows guests without a rate limit")
		self.assertEqual(guests, GUEST_METHODS)

	def test_pentest_checklist_lists_every_guest_method(self):
		"""F180: website/src/content/docs/reference/security.md must cover each guest endpoint, so a new one is not missed in a release check."""
		doc = API.parent.parent / "website" / "src" / "content" / "docs" / "reference" / "security.md"
		if not doc.exists():  # an installed copy has no website folder
			self.skipTest("website/src/content/docs/reference/security.md not in this checkout")
		text = doc.read_text()
		for name in GUEST_METHODS:
			self.assertIn(
				f"`{name}`", text, f"{name} is missing from website/src/content/docs/reference/security.md"
			)

	def test_every_method_names_its_http_verbs_and_changes_need_post(self):
		changing = (
			"cancel",
			"change",
			"sign",
			"finish",
			"start",
			"save",
			"mark_read",
			"install_presets",
			"request",
		)
		for name, decs in methods():
			call = decs["whitelist"]
			listed = None
			if isinstance(call, ast.Call):
				for k in call.keywords:
					if k.arg == "methods":
						listed = ast.literal_eval(k.value)
			self.assertIsNotNone(listed, f"{name} must name its HTTP methods")
			fn = name.split(".")[1]
			if fn.startswith(changing) and not fn.endswith("_preview"):
				self.assertEqual(listed, ["POST"], f"{name} changes data and must be POST only")
