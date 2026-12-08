"""Sample data reset and clear (F213).

Sample items are the ones the setup wizard and the demo data create (known names, "Sample ..." and
"Demo ..."). `preview` counts them, `clear` deletes the ones nothing refers to (a sample item with a booking
line is kept and reported), and `reset` clears, then runs the wizard again for a business type. Real items,
bookings and customers are never touched. Repeating a clear is harmless.
"""

import frappe
from frappe import _

from frappe_rental.services.setup import demo, wizard

ITEM, UNIT, CARD = "Rental Item", "Rental Unit", "Rental Rate Card"


def sample_item_names() -> set[str]:
	names = {item for bundle in wizard.BUSINESS_TYPES.values() for (item, _r, _u) in bundle["types"].values()}
	names |= set(demo.ITEMS) | {v[0] for v in demo.PRESET_ITEMS.values()}
	return names


def _items() -> list[str]:
	"""Named samples plus the sample items made by preset installs (name starts with Sample or نموذج)."""
	names = frappe.get_all(ITEM, filters={"item_name": ["in", sorted(sample_item_names())]}, pluck="name")
	for prefix in ("Sample ", "نموذج "):
		names += frappe.get_all(ITEM, filters={"item_name": ["like", f"{prefix}%"]}, pluck="name")
	return list(dict.fromkeys(names))


def _in_use(item: str) -> bool:
	if frappe.db.exists("Rental Booking Line", {"rental_item": item}):
		return True
	units = frappe.get_all(UNIT, filters={"rental_item": item}, pluck="name")
	return bool(units) and bool(frappe.db.exists("Rental Booking Line", {"rental_unit": ["in", units]}))


def preview() -> dict:
	items = _items()
	return {
		"items": len(items),
		"units": frappe.db.count(UNIT, {"rental_item": ["in", items or [""]]}),
		"in_use": [i for i in items if _in_use(i)],
	}


def _check() -> None:
	for doctype in (ITEM, UNIT, CARD):
		if not frappe.has_permission(doctype, "delete"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)


def clear() -> dict:
	_check()
	out = {"items": [], "units": [], "rate_cards": [], "kept": []}
	for item in _items():
		if _in_use(item):
			out["kept"].append(item)
			continue
		card, item_code = frappe.db.get_value(ITEM, item, ["rate_card", "item_code"])
		units = frappe.get_all(UNIT, filters={"rental_item": item}, pluck="name")
		frappe.db.savepoint("rental_sample_clear")
		try:
			for unit in units:
				frappe.delete_doc(UNIT, unit)
			if item_code:
				# the ERPNext Item the sync made links back to this item, so unlink, delete it, then the item
				frappe.db.set_value(ITEM, item, "item_code", None, update_modified=False)
				frappe.delete_doc("Item", item_code)
			frappe.delete_doc(ITEM, item)
		except (frappe.LinkExistsError, frappe.ValidationError):
			frappe.db.rollback(save_point="rental_sample_clear")
			out["kept"].append(item)
			continue
		out["units"] += units
		out["items"].append(item)
		if (
			card
			and frappe.db.exists(CARD, card)
			and not frappe.db.exists(ITEM, {"rate_card": card})
			and _is_sample_card(card)
		):
			try:
				frappe.delete_doc(CARD, card)
				out["rate_cards"].append(card)
			except frappe.LinkExistsError:
				pass
	return out


def _is_sample_card(card: str) -> bool:
	return (
		card in demo.CARDS
		or card in demo.EXTRA_CARDS
		or card.startswith((*sample_item_names(), "Sample ", "نموذج "))
	)


def reset(kind: str) -> dict:
	"""Clear the sample data, then install the wizard's sample for ``kind`` again."""
	cleared = clear()
	return {"cleared": cleared, "created": wizard.apply(kind, None, True)}
