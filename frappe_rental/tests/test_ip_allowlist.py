"""IP allow-list for the staff app (F174)."""

from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.setup import ip_allowlist as ip

LIST = "203.0.113.0/24, 198.51.100.7\nnot-an-address"
STAFF = {"Rental Agent"}


class TestIpAllowlist(FrappeTestCase):
	def test_allowed_matches_networks_and_single_addresses(self):
		self.assertTrue(ip.allowed("203.0.113.50", LIST))
		self.assertTrue(ip.allowed("198.51.100.7", LIST))
		self.assertFalse(ip.allowed("198.51.100.8", LIST))
		self.assertFalse(ip.allowed("garbage", LIST))
		self.assertTrue(ip.allowed("192.0.2.1", ""))  # empty list allows all
		self.assertTrue(ip.allowed("192.0.2.1", "typo only"))  # no valid entry: not a lock-out

	def test_blocked_only_for_staff_on_guarded_paths(self):
		api = "/api/method/frappe_rental.api.booking.list"
		self.assertTrue(ip.blocked("a@x.com", STAFF, api, "192.0.2.1", LIST))
		self.assertFalse(ip.blocked("a@x.com", STAFF, api, "203.0.113.9", LIST))
		self.assertFalse(ip.blocked("a@x.com", STAFF | {"System Manager"}, api, "192.0.2.1", LIST))
		self.assertFalse(ip.blocked("a@x.com", {"Customer"}, api, "192.0.2.1", LIST))
		self.assertFalse(ip.blocked("Guest", set(), api, "192.0.2.1", LIST))
		self.assertFalse(ip.blocked("a@x.com", STAFF, "/rental/catalogue", "192.0.2.1", LIST))
		self.assertTrue(ip.blocked("a@x.com", STAFF, "/app/rental-booking", "192.0.2.1", LIST))

	def test_blocklist_hits_everyone_but_system_managers(self):
		bad = "192.0.2.0/24"
		api = "/api/method/frappe_rental.api.public.items"
		self.assertTrue(ip.is_banned("Guest", set(), api, "192.0.2.9", bad))
		self.assertTrue(ip.is_banned("c@x.com", {"Customer"}, "/rental/catalogue", "192.0.2.9", bad))
		self.assertFalse(ip.is_banned("c@x.com", {"Customer"}, api, "203.0.113.1", bad))
		self.assertFalse(ip.is_banned("a@x.com", {"System Manager"}, api, "192.0.2.9", bad))
		self.assertFalse(ip.is_banned("Guest", set(), "/login", "192.0.2.9", bad))
		self.assertFalse(ip.is_banned("Guest", set(), api, "garbage", bad))
