"""Custom dashboards (F138): which tiles show on the Dashboard, in which order, saved per user or per role.

A layout is an ordered list of tile keys. The one saved for the user wins, then the one for the user's
first role that has one (managers can set a layout for a role), then the default (every tile). Tiles a
later version removes are dropped on read and tiles it adds appear at the end, so old layouts keep working.
"""

import json

import frappe
from frappe import _

TILES = {
	"kpi_active": {"label": "Active bookings", "kind": "kpi"},
	"kpi_out": {"label": "Checked out", "kind": "kpi"},
	"kpi_overdue": {"label": "Overdue", "kind": "kpi"},
	"kpi_revenue": {"label": "Revenue this month", "kind": "kpi"},
	"board_arrivals": {"label": "Arrivals today", "kind": "board"},
	"board_departures": {"label": "Departures today", "kind": "board"},
	"board_in_house": {"label": "In use", "kind": "board"},
	"board_overdue": {"label": "Overdue returns", "kind": "board"},
}
ROLE_ORDER = ("Rental Admin", "Rental Manager", "Rental Agent", "Rental Accountant", "Rental Technician")


def catalogue() -> list[dict]:
	return [{"key": k, "label": _(v["label"]), "kind": v["kind"]} for k, v in TILES.items()]


def _clean(tiles) -> list[dict]:
	"""Known tile keys only, no duplicates; ``hidden`` kept as 0/1."""
	if isinstance(tiles, str):
		tiles = json.loads(tiles or "[]")
	if not isinstance(tiles, list):
		frappe.throw(_("A dashboard layout is a list of tiles"))
	out, seen = [], set()
	for t in tiles:
		key = t.get("key") if isinstance(t, dict) else t
		if key not in TILES:
			frappe.throw(_("Unknown dashboard tile {0}").format(key))
		if key not in seen:
			seen.add(key)
			out.append({"key": key, "hidden": 1 if isinstance(t, dict) and t.get("hidden") else 0})
	return out


def _complete(tiles: list[dict]) -> list[dict]:
	known = [t for t in tiles if t["key"] in TILES]
	have = {t["key"] for t in known}
	return known + [{"key": k, "hidden": 0} for k in TILES if k not in have]


def layout_key(scope: str, target: str) -> str:
	return f"{scope.lower()}:{target}"


def set_key(doc) -> None:
	target = doc.role if doc.scope == "Role" else doc.user
	if not target:
		frappe.throw(_("Choose the {0} this layout is for").format(_(doc.scope)))
	doc.layout_key = layout_key(doc.scope, target)


def validate_doc(doc) -> None:
	set_key(doc)
	doc.tiles = json.dumps(_clean(doc.tiles or "[]"))


def _saved(scope: str, target: str) -> list[dict] | None:
	raw = frappe.db.get_value("Rental Dashboard Layout", layout_key(scope, target), "tiles")
	return _complete(_clean(raw)) if raw else None


def get_layout(user: str | None = None) -> dict:
	user = user or frappe.session.user
	layout = _saved("User", user)
	source = "user" if layout else None
	if not layout:
		roles = set(frappe.get_roles(user))
		for role in [*ROLE_ORDER, *sorted(roles - set(ROLE_ORDER))]:
			if role in roles and (layout := _saved("Role", role)):
				source = f"role:{role}"
				break
	return {
		"tiles": layout or _complete([]),
		"source": source or "default",
		"catalogue": catalogue(),
	}


def save_layout(tiles, scope: str = "User", role: str | None = None) -> dict:
	"""Save the layout for the current user, or (managers) for a role."""
	tiles = _clean(tiles)
	if scope == "Role":
		if not role or not frappe.db.exists("Role", role):
			frappe.throw(_("Choose a role"))
		if not frappe.has_permission("Rental Dashboard Layout", "write"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		target, ignore = role, False
	elif scope == "User":
		target, ignore = frappe.session.user, True  # own layout only; the target is never taken from input
	else:
		frappe.throw(_("Unknown scope {0}").format(scope))
	key = layout_key(scope, target)
	values = {
		"layout_key": key,
		"scope": scope,
		"tiles": json.dumps(tiles),
		"role": target if scope == "Role" else None,
		"user": target if scope == "User" else None,
	}
	if frappe.db.exists("Rental Dashboard Layout", key):
		doc = frappe.get_doc("Rental Dashboard Layout", key)
		doc.update(values)
		doc.save(ignore_permissions=ignore)
	else:
		doc = frappe.get_doc({"doctype": "Rental Dashboard Layout", **values})
		doc.insert(ignore_permissions=ignore)
	return get_layout()


def reset_layout(scope: str = "User", role: str | None = None) -> dict:
	if scope == "Role":
		if not frappe.has_permission("Rental Dashboard Layout", "delete"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		key, ignore = layout_key("Role", role or ""), False
	else:
		key, ignore = layout_key("User", frappe.session.user), True
	if frappe.db.exists("Rental Dashboard Layout", key):
		frappe.delete_doc("Rental Dashboard Layout", key, ignore_permissions=ignore)
	return get_layout()
