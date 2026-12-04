"""IP allow-list for the staff app (F174).

Rental Settings ``staff_ip_allowlist`` lists addresses or networks. When it is not empty, a user with a rental
staff role (other than a System Manager) may call the rental API or open the desk only from a listed address.
Customers, guests and public pages are never affected. A malformed entry is ignored, and when no entry is
valid the list is treated as empty so a typo cannot lock everyone out.
"""

import ipaddress

import frappe
from frappe import _

STAFF_ROLES = {"Rental Manager", "Rental Agent", "Rental Accountant"}
GUARDED = ("/api/method/frappe_rental.", "/app")


def networks(value: str | None) -> list:
	out = []
	for part in (value or "").replace(",", "\n").splitlines():
		part = part.strip()
		if not part:
			continue
		try:
			out.append(ipaddress.ip_network(part, strict=False))
		except ValueError:
			continue
	return out


def allowed(ip: str | None, value: str | None) -> bool:
	nets = networks(value)
	if not nets:
		return True
	try:
		addr = ipaddress.ip_address((ip or "").strip())
	except ValueError:
		return False
	return any(addr in n for n in nets)


def blocked(user: str, roles: set[str], path: str, ip: str | None, value: str | None) -> bool:
	if user in ("Guest", "Administrator") or not path.startswith(GUARDED):
		return False
	if "System Manager" in roles or not (STAFF_ROLES & roles):
		return False
	return not allowed(ip, value)


def check() -> None:
	"""``before_request`` hook."""
	request = getattr(frappe.local, "request", None)
	user = frappe.session.user
	if not request or user == "Guest" or not request.path.startswith(GUARDED):
		return
	value = frappe.db.get_single_value("Rental Settings", "staff_ip_allowlist")
	if not value:
		return
	if blocked(
		user, set(frappe.get_roles(user)), request.path, getattr(frappe.local, "request_ip", None), value
	):
		frappe.throw(_("Staff access is not allowed from this address"), frappe.PermissionError)
