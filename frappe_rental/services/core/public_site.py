"""Public website data (T34): published items only, no customer data.

Everything here is safe for Guest: it reads published Rental Items, their prices and day-level availability
counts. Callers in ``api.public`` add rate limits.
"""

import json
import re

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime

from frappe_rental.services.core import media, reviews
from frappe_rental.services.core import search as search_service

PAGE = 24


def page_language(lang=None) -> str:
	"""The language to show item text in: the request's ``lang`` if it looks like a language code, else the session's."""
	lang = (lang or frappe.local.lang or "en").replace("_", "-")
	return lang if re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})?", lang) else "en"


def translations(items: list[str], lang=None) -> dict[str, dict]:
	"""Per item, the translated ``item_name`` and ``description`` for ``lang`` (F077). The exact code wins over the
	base language (``pt-BR`` then ``pt``); items without a translation are left out, so callers keep the original."""
	lang = page_language(lang)
	codes = list(dict.fromkeys((lang, lang.split("-")[0])))
	if not items or codes == ["en"]:
		return {}
	rows = frappe.get_all(
		"Rental Item Translation",
		filters={"parent": ["in", items], "parenttype": "Rental Item", "language": ["in", codes]},
		fields=["parent", "language", "item_name", "description"],
	)
	out: dict[str, dict] = {}
	for code in reversed(codes):  # base first, so the exact code overwrites it
		for r in rows:
			if r.language == code:
				cur = out.setdefault(r.parent, {})
				for key in ("item_name", "description"):
					if r.get(key):
						cur[key] = r[key]
	return out


def localise(items: list, lang=None) -> list:
	"""Overlay translated names on catalogue rows (dicts with ``name`` and ``item_name``)."""
	tr = translations([i["name"] for i in items], lang)
	for i in items:
		if tr.get(i["name"], {}).get("item_name"):
			i["item_name"] = tr[i["name"]]["item_name"]
	return items


def _published(name: str) -> frappe._dict:
	if not isinstance(name, str) or not name or len(name) > 140:
		frappe.throw(_("This item is not available"), frappe.DoesNotExistError)
	row = frappe.db.get_value(
		"Rental Item",
		{"name": name, "is_published": 1},
		["name", "item_name", "rental_type", "location", "rate_card", "route", "image", "capacity_people"],
		as_dict=True,
	)
	if not row:
		frappe.throw(_("This item is not available"), frappe.DoesNotExistError)
	return row


def list_items(
	rental_type=None,
	location=None,
	qty=1,
	from_datetime=None,
	to_datetime=None,
	start=0,
	guests=None,
	lang=None,
) -> dict:
	"""Published items, filtered. With dates, only items with a free unit, and their price for the period."""
	filters = {"is_published": 1}
	if rental_type:
		filters["rental_type"] = rental_type
	if location:
		filters["location"] = location
	if cint(guests):
		filters["capacity_people"] = [">=", cint(guests)]
	items = frappe.get_all(
		"Rental Item",
		filters=filters,
		fields=["name", "item_name", "rental_type", "location", "route", "image", "capacity_people"],
		order_by="item_name asc",
	)
	prices = {}
	if from_datetime and to_datetime and items:
		from frappe_rental.services.core import booking as booking_service

		names = {i.name for i in items}
		free = search_service.search(
			booking_service.moment(from_datetime, _("From")),
			booking_service.moment(to_datetime, _("To")),
			rental_type=rental_type,
			qty=flt(qty) or 1,
			location=location,
		)
		for row in free:
			if row["rental_item"] in names and row["rental_item"] not in prices:
				prices[row["rental_item"]] = {"price": row.get("price"), "currency": row.get("currency")}
		items = [i for i in items if i.name in prices]
	start = max(cint(start), 0)
	page = items[start : start + PAGE]
	for i in page:
		i.update(prices.get(i.name, {}))
	localise(page, lang)
	return {"items": page, "total": len(items), "start": start, "page_length": PAGE}


def filter_options() -> dict:
	types = frappe.get_all("Rental Item", filters={"is_published": 1}, pluck="rental_type", distinct=True)
	locations = frappe.get_all("Rental Item", filters={"is_published": 1}, pluck="location", distinct=True)
	return {
		"rental_types": sorted(t for t in types if t),
		"locations": sorted(loc for loc in locations if loc),
	}


def quote(item: str, from_datetime, to_datetime, qty=1, lang=None, display_currency=None) -> dict:
	from frappe_rental.services.core import booking as booking_service

	row = _published(item)
	doc = frappe.get_doc(
		{
			"doctype": "Rental Booking",
			"rental_type": row.rental_type,
			"location": row.location,
			"from_datetime": from_datetime,
			"to_datetime": to_datetime,
			"lines": [{"rental_item": row.name, "qty": flt(qty) or 1}],
		}
	)
	booking_service.validate_booking(doc)
	booking_service.apply_pricing(doc)
	free = search_service.search(
		get_datetime(from_datetime),
		get_datetime(to_datetime),
		rental_item=row.name,
		qty=flt(qty) or 1,
		with_price=False,
	)
	shown = _display_price(doc, display_currency)
	return {
		**shown,
		"currencies": frappe.get_all(
			"Currency", filters={"enabled": 1}, pluck="name", order_by="name", limit=40
		),
		"item": row.name,
		"item_name": translations([row.name], lang).get(row.name, {}).get("item_name") or row.item_name,
		"available": bool(free),
		"currency": doc.currency,
		"net_total": doc.net_total,
		"total_taxes": doc.total_taxes,
		"grand_total": doc.grand_total,
		"deposit_required": doc.deposit_required,
		"lines": [
			{"time_unit": ln.time_unit, "units": ln.units, "rate": ln.rate, "amount": ln.amount}
			for ln in doc.lines
		],
	}


def _display_price(doc, display_currency) -> dict:
	"""An indicative grand total in the guest's currency (F034 carryover). It is not locked: the booking itself is
	priced and invoiced in its own currency, and says so next to the figure."""
	if not display_currency or display_currency == doc.currency:
		return {}
	if not frappe.db.exists("Currency", {"name": display_currency, "enabled": 1}):
		frappe.throw(_("Unknown currency"))
	from frappe_rental.services.core import currency_quote

	rate = currency_quote.lookup_rate(doc.currency, display_currency, doc.from_datetime)
	if rate <= 0:
		return {}  # no rate on file: show the booking currency only
	return {
		"display_currency": display_currency,
		"exchange_rate": rate,
		"display_total": flt(flt(doc.grand_total) * rate, 2),
	}


def calendar(item: str, year: int, month: int) -> dict:
	"""Per day: 'free', 'partial' or 'busy' for the item as a whole (counts are not shown to guests)."""
	_published(item)
	days = search_service.calendar(year, month, rental_item=item)
	out = {}
	for day, c in days.items():
		out[day] = "free" if c.get("free") else ("partial" if c.get("partial") else "busy")
	return out


def item_context(doc) -> dict:
	"""Extra context for the item page: gallery, SEO tags and the 'from' price. The item's name and description
	are shown in the page language when the item has a translation (F077)."""
	tr = translations([doc.name], frappe.form_dict.get("lang")).get(doc.name, {})
	if tr.get("item_name"):
		doc.item_name = tr["item_name"]
	if tr.get("description"):
		doc.description = tr["description"]
	gallery = [i.image for i in doc.images or [] if i.image] or ([doc.image] if doc.image else [])
	card = frappe.get_cached_doc("Rental Rate Card", doc.rate_card) if doc.rate_card else None
	rates = sorted((r for r in (card.rates if card else []) if not r.rental_unit), key=lambda r: flt(r.rate))
	from_rate = rates[0] if rates else None
	description = frappe.utils.strip_html(doc.description or "")[:160]
	return {
		"structured_data": structured_data(doc, gallery, description, from_rate, card),
		"gallery": gallery,
		"reviews": reviews.summary(doc.name),
		"media": media.gallery_media(doc),
		"from_rate": {"rate": from_rate.rate, "time_unit": from_rate.time_unit, "currency": card.currency}
		if from_rate
		else None,
		"metatags": {
			"title": doc.item_name,
			"description": description or doc.item_name,
			"image": gallery[0] if gallery else None,
			"og:type": "product",
		},
	}


def structured_data(doc, gallery, description, from_rate, card) -> str:
	"""schema.org Product with an Offer for the item page (F078), as JSON safe to place inside a script tag."""
	data = {
		"@context": "https://schema.org",
		"@type": "Product",
		"name": doc.item_name,
		"description": description or doc.item_name,
		"url": frappe.utils.get_url(f"/{doc.route}") if doc.get("route") else frappe.utils.get_url(),
	}
	if gallery:
		data["image"] = [frappe.utils.get_url(i) for i in gallery]
	if from_rate:
		data["offers"] = {
			"@type": "Offer",
			"price": flt(from_rate.rate),
			"priceCurrency": card.currency,
			"availability": "https://schema.org/InStock",
		}
	return json.dumps(data).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
