"""A006: every whitelisted endpoint in ``api/`` is guarded.

An endpoint is guarded when it (or a private helper it calls, up to three levels) calls a shared guard from
``frappe_rental.permissions`` or Frappe's own ``has_permission`` / ``only_for``. Endpoints that are open to
guests (``allow_guest=True``) must be listed in GUEST with the reason they are open.
"""

import ast
import pathlib
import unittest

import frappe_rental.api as api_pkg

GUARDS = {
	"has_permission",
	"only_for",
	"check_permission",
	"require_roles",
	"require_perm",
	"require_signed_in",
	"require_staff",
	"require_admin",
}

# module.function -> why it is open to guests
GUEST = {
	"checkout.extras": "public checkout page, token checked in the service",
	"checkout.waiver_offer": "public checkout page, token checked in the service",
	"checkout.start": "public checkout page, creates a session from a booking token",
	"contract.verify_signed": "public signature verification by code",
	"health.check": "uptime probe, returns no data",
	"ical.feed": "calendar subscription, secret feed token",
	"payment.stripe_webhook": "payment provider webhook, signature verified",
	"payment.tap_webhook": "payment provider webhook, signature verified",
	"public.items": "public catalogue of published items",
	"public.quote": "public price quote for published items",
	"public.calendar": "public availability of published items",
	"quote.view_by_token": "customer opens a quote by secret token",
	"quote.respond_by_token": "customer answers a quote by secret token",
	"v1.openapi_spec": "public API description",
	"v1.catalogue": "public API, key checked by api_gateway",
	"v1.availability": "public API, key checked by api_gateway",
	"v1.bookings": "public API, key checked by api_gateway",
	"v1.booking": "public API, key checked by api_gateway",
	"v1.create_booking": "public API, key checked by api_gateway",
	"v1.usage": "public API, key checked by api_gateway",
}


def _calls(node) -> set[str]:
	out = set()
	for c in ast.walk(node):
		if isinstance(c, ast.Call):
			f = c.func
			out.add(f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", ""))
	return out


def _endpoints():
	root = pathlib.Path(api_pkg.__file__).parent
	for path in sorted(root.glob("*.py")):
		tree = ast.parse(path.read_text())
		fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
		for fn in fns.values():
			deco = [ast.unparse(d) for d in fn.decorator_list if "whitelist" in ast.unparse(d)]
			if deco:
				yield path.stem, fn, fns, "allow_guest=True" in deco[0]


def _guarded(fn, fns, depth=0) -> bool:
	calls = _calls(fn)
	if calls & GUARDS:
		return True
	return depth < 3 and any(_guarded(fns[c], fns, depth + 1) for c in calls if c in fns and c != fn.name)


class TestEndpointGuards(unittest.TestCase):
	def test_every_endpoint_is_guarded(self):
		unguarded, guests = [], set()
		for module, fn, fns, guest in _endpoints():
			key = f"{module}.{fn.name}"
			if guest:
				guests.add(key)
			elif not _guarded(fn, fns):
				unguarded.append(key)
		self.assertEqual(unguarded, [], "Endpoints without a permission guard")
		self.assertEqual(guests, set(GUEST), "Guest endpoints must match the GUEST list with reasons")
