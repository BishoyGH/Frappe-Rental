"""Public catalogue (T34): /rentals, server-rendered with filters from the query string."""

from urllib.parse import urlencode

import frappe
from frappe import _

from frappe_rental.services.core import public_site

no_cache = 1


def lite_mode(args) -> bool:
	"""Low-bandwidth mode (F168): ``?lite=1``, or the browser's data-saver header, drops the item photos."""
	if args.get("lite") in ("0", 0):
		return False
	if args.get("lite") in ("1", 1):
		return True
	headers = (
		getattr(frappe.local.request, "headers", None) if getattr(frappe.local, "request", None) else None
	)
	return bool(headers and (headers.get("Save-Data") or "").lower() == "on")


def get_context(context):
	args = frappe.form_dict
	context.title = _("Rentals")
	context.filters = {k: args.get(k) or "" for k in ("rental_type", "location", "from", "to", "guests")}
	context.options = public_site.filter_options()
	error = None
	try:
		result = public_site.list_items(
			rental_type=args.get("rental_type") or None,
			location=args.get("location") or None,
			from_datetime=args.get("from") or None,
			to_datetime=args.get("to") or None,
			guests=args.get("guests") or None,
			start=args.get("start") or 0,
			lang=args.get("lang") or None,
		)
	except frappe.ValidationError as e:
		result = {"items": [], "total": 0, "start": 0, "page_length": public_site.PAGE}
		error = str(e)
	context.lite = lite_mode(args)
	keep = {k: v for k, v in context.filters.items() if v}
	context.lite_url = "?" + urlencode({**keep, "lite": 0 if context.lite else 1})
	context.result = result
	context.error = error
	context.metatags = {
		"title": _("Rentals"),
		"description": _("Browse what you can rent and check the price."),
	}
	return context
