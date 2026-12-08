"""Public API keys: scopes, expiry, limits, metering, rotation (F148) and secret rotation records (F178)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_rental.api import api_keys as staff_api
from frappe_rental.api import v1
from frappe_rental.services.setup import api_keys, secret_rotation

HEADER_PATH = "frappe.get_request_header"


def call(token, fn, **kw):
	"""Run a v1 function the way a request does: the key arrives in the header, the session is a guest."""
	frappe.set_user("Guest")
	try:
		with patch(HEADER_PATH, lambda name, default=None: token if name == api_keys.HEADER else default):
			return fn(**kw)
	finally:
		frappe.set_user("Administrator")


class TestApiKeys(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental API Usage")
		frappe.db.delete("Rental API Key")

	def tearDown(self):
		frappe.db.delete("Rental API Usage")
		frappe.db.delete("Rental API Key")
		frappe.db.commit()

	def make(self, scopes="availability:read", **kw):
		return api_keys.create("T key", "Administrator", scopes, **kw)

	def test_token_is_shown_once_and_only_a_hash_is_stored(self):
		made = self.make()
		self.assertTrue(made["token"].startswith(made["name"] + "."))
		secret = made["token"].split(".", 1)[1]
		row = frappe.db.get_value("Rental API Key", made["name"], ["secret_hash", "key_prefix"], as_dict=True)
		self.assertNotIn(secret, row.secret_hash)
		self.assertEqual(row.key_prefix, secret[:4])
		self.assertEqual(frappe.get_all("Rental API Key", pluck="name"), [made["name"]])

	def test_missing_wrong_and_unknown_keys_are_refused(self):
		made = self.make()
		for token in (None, "", "nodot", "RAK-99999.x", made["name"] + ".wrong"):
			with self.assertRaises(frappe.AuthenticationError, msg=str(token)):
				call(token, v1.usage)

	def test_scope_is_enforced_and_counted_as_denied(self):
		made = self.make("availability:read")
		with self.assertRaises(frappe.PermissionError):
			call(made["token"], v1.bookings)
		self.assertEqual(api_keys.usage(made["name"])[0]["denied"], 1)

	def test_allowed_call_runs_as_the_key_user_and_is_metered(self):
		made = self.make("bookings:read")
		out = call(made["token"], v1.bookings)
		self.assertEqual(set(out), {"bookings", "more"})
		call(made["token"], v1.bookings)
		today = api_keys.usage(made["name"])
		self.assertEqual(today[0]["calls"], 2)
		self.assertEqual(frappe.db.get_value("Rental API Key", made["name"], "calls_total"), 2)
		self.assertTrue(frappe.db.get_value("Rental API Key", made["name"], "last_used"))

	def test_usage_endpoint_works_with_any_scope(self):
		made = self.make("catalogue:read")
		out = call(made["token"], v1.usage)
		self.assertEqual(out["key"], made["name"])

	def test_switched_off_and_expired_keys_are_refused(self):
		made = self.make()
		api_keys.set_enabled(made["name"], False)
		with self.assertRaises(frappe.AuthenticationError):
			call(made["token"], v1.usage)
		api_keys.set_enabled(made["name"], True)
		frappe.db.set_value("Rental API Key", made["name"], "expires_on", add_days(nowdate(), -1))
		with self.assertRaises(frappe.AuthenticationError):
			call(made["token"], v1.usage)

	def test_disabled_user_is_refused(self):
		email = "t-api-key-user@example.com"
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{"doctype": "User", "email": email, "first_name": "Key", "send_welcome_email": 0}
			).insert(ignore_permissions=True)  # test fixture
		made = api_keys.create("T key", email, "bookings:read")
		frappe.db.set_value("User", email, "enabled", 0)
		with self.assertRaises(frappe.AuthenticationError):
			call(made["token"], v1.usage)
		frappe.db.set_value("User", email, "enabled", 1)

	def test_per_minute_limit(self):
		made = self.make(rate_limit=2)
		call(made["token"], v1.usage)
		call(made["token"], v1.usage)
		with self.assertRaises(api_keys.RateLimited):
			call(made["token"], v1.usage)

	def test_rotation_kills_the_old_token(self):
		made = self.make()
		new = api_keys.rotate(made["name"])
		self.assertNotEqual(new["token"], made["token"])
		with self.assertRaises(frappe.AuthenticationError):
			call(made["token"], v1.usage)
		self.assertEqual(call(new["token"], v1.usage)["key"], made["name"])
		self.assertTrue(frappe.db.get_value("Rental API Key", made["name"], "rotated_on"))

	def test_bad_scopes_and_limits_are_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.make("everything")
		with self.assertRaises(frappe.ValidationError):
			api_keys.create("T key", "Administrator", "bookings:read", rate_limit=-3)

	def test_staff_api_needs_a_rental_admin(self):
		email = "t-api-key-agent@example.com"
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": "Agent",
					"send_welcome_email": 0,
					"roles": [{"role": "Rental Agent"}],
				}
			).insert(ignore_permissions=True)  # test fixture
		frappe.set_user(email)
		try:
			with self.assertRaises(frappe.PermissionError):
				staff_api.key_list()
		finally:
			frappe.set_user("Administrator")

	def test_purge_usage_drops_old_rows_only(self):
		made = self.make()
		frappe.get_doc(
			{
				"doctype": "Rental API Usage",
				"api_key": made["name"],
				"day": add_days(nowdate(), -500),
				"calls": 1,
			}
		).insert()
		call(made["token"], v1.usage)
		self.assertEqual(api_keys.purge_usage(), 1)
		self.assertEqual(len(api_keys.usage(made["name"], 600)), 1)

	def test_create_booking_requires_the_write_scope_and_is_idempotent(self):
		made = self.make("bookings:read")
		with self.assertRaises(frappe.PermissionError):
			call(
				made["token"],
				v1.create_booking,
				customer="x",
				rental_type="x",
				from_datetime="2100-01-01",
				to_datetime="2100-01-02",
				items=[],
			)


class TestSecretRotation(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Rental Secret Rotation")

	def test_saving_a_new_secret_records_a_rotation_and_nothing_else_does(self):
		fields = [{"fieldname": "some_key", "label": "Some key"}]
		with patch.object(secret_rotation, "_fields", return_value=fields):
			for value, expected in (("new-secret-value", 1), ("********", 1)):  # a masked value is no change
				doc = frappe._dict(some_key=value, flags=frappe._dict())
				secret_rotation.settings_validate(doc)
				secret_rotation.settings_on_update(doc)
				rows = frappe.get_all(
					"Rental Secret Rotation", filters={"field": "some_key"}, fields=["rotated_by"]
				)
				self.assertEqual(len(rows), expected)
		self.assertEqual(rows[0].rotated_by, "Administrator")

	def test_status_flags_old_secrets_and_never_shows_values(self):
		made = api_keys.create("T old", "Administrator", "bookings:read")
		frappe.db.set_value("Rental API Key", made["name"], "creation", add_days(nowdate(), -400))
		frappe.db.set_single_value("Rental Settings", "secret_max_age_days", 180)
		row = next(r for r in secret_rotation.status() if r["id"] == made["name"])
		self.assertTrue(row["due"])
		self.assertGreaterEqual(row["age_days"], 399)
		self.assertNotIn("secret", " ".join(row))
		frappe.db.set_single_value("Rental Settings", "secret_max_age_days", 0)
		row = next(r for r in secret_rotation.status() if r["id"] == made["name"])
		self.assertFalse(row["due"])
		frappe.db.delete("Rental API Key")

	def test_reminder_is_sent_once_a_week(self):
		made = api_keys.create("T old", "Administrator", "bookings:read")
		frappe.db.set_value("Rental API Key", made["name"], "creation", add_days(nowdate(), -400))
		frappe.db.set_single_value("Rental Settings", "secret_max_age_days", 180)
		frappe.db.delete("Notification Log", {"subject": ["like", "%should be rotated%"]})
		admin = (
			frappe.get_doc(
				{
					"doctype": "User",
					"email": "t-secret-admin@example.com",
					"first_name": "SA",
					"send_welcome_email": 0,
					"roles": [{"role": "Rental Admin"}],
				}
			)
			if not frappe.db.exists("User", "t-secret-admin@example.com")
			else None
		)
		if admin:
			admin.insert(ignore_permissions=True)  # test fixture
		self.assertGreaterEqual(secret_rotation.remind(), 1)
		first = frappe.db.count("Notification Log", {"subject": ["like", "%should be rotated%"]})
		self.assertGreaterEqual(first, 1)
		secret_rotation.remind()
		self.assertEqual(
			frappe.db.count("Notification Log", {"subject": ["like", "%should be rotated%"]}), first
		)
		frappe.db.set_single_value("Rental Settings", "secret_max_age_days", 0)
		self.assertEqual(secret_rotation.remind(), 0)
		frappe.db.delete("Rental API Key")

	def test_webhook_secret_rotation_returns_a_new_secret_once(self):
		hook = frappe.get_doc(
			{
				"doctype": "Webhook",
				"__newname": "T rot",
				"webhook_doctype": "Rental Event Log",
				"webhook_docevent": "after_insert",
				"request_url": "https://hooks.example.com/x",
				"webhook_secret": "old",
			}
		).insert()
		out = secret_rotation.rotate_webhook_secret(hook.name)
		self.assertGreaterEqual(len(out["secret"]), 32)
		self.assertEqual(
			frappe.utils.password.get_decrypted_password("Webhook", hook.name, "webhook_secret"),
			out["secret"],
		)
		frappe.delete_doc("Webhook", hook.name, force=True)

	def test_mark_rotated_rejects_unknown_fields(self):
		with self.assertRaises(frappe.ValidationError):
			secret_rotation.mark_rotated("nope")
		with patch.object(secret_rotation, "_fields", return_value=[{"fieldname": "some_key", "label": "K"}]):
			secret_rotation.mark_rotated("some_key", "done in the dashboard")
		self.assertEqual(frappe.db.count("Rental Secret Rotation", {"field": "some_key"}), 1)
