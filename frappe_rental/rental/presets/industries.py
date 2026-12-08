"""Industry catalogue: archetypes (how a kind of rental behaves) plus one row per industry.

Pure data, no Frappe imports, so it can be unit tested without a site. `services/setup/industry_presets.py`
turns each row into Rental Type, deposit rule, checklist and terms.

An industry row is (name, category, archetype, field keys, options). Field keys point into FIELDS, so a
fieldname always has one type across every industry (custom fields are shared on Rental Item).
Options: time_unit, unit/customer/period (terminology), meter_unit, deposit (percent), checks (extra
checklist lines), min_duration, max_duration, tags (search words).
"""

from frappe_rental.rental.presets.loader import load_json, tuplify

CHECK_OUT, RETURN, BOTH = "Check-out", "Return", "Both"

_DATA = load_json("industries")
# fieldname -> (label, fieldtype, options); all apply to Rental Item
FIELDS = tuplify(_DATA["fields"])
ARCHETYPES = tuplify(_DATA["archetypes"])
CLAUSES = tuplify(_DATA["clauses"])


def _i(name, category, archetype, fields="", **options):
	return (name, category, archetype, fields.split(), options)


# one row per industry: (name, category, archetype, field keys, options); data in data/industries.json
INDUSTRIES = [(r[0], r[1], r[2], list(r[3]), tuplify(r[4])) for r in _DATA["industries"]]


TERMS = ("unit", "customer", "period")


def _egypt():
	"""Egypt market presets (F265 to F267): one data row each, see `egypt.py`."""
	from frappe_rental.rental.presets import egypt

	taken = {egypt.key(r[0]) for r in INDUSTRIES}
	out = []
	for en, _ar, category, archetype, unit in egypt.rows(taken):
		dunit, customer = egypt.DEFAULT_WORDS[archetype]
		options = {"unit": unit or dunit, "customer": customer}
		if category == "Community":
			options["deposit"] = 0  # free or donation based, no deposit by default
		out.append(_i(en, category, archetype, "", **options))
	return out


INDUSTRIES += _egypt()
