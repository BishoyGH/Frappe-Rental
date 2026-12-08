"""Per-language preset data (F263, F268). Pure data, no Frappe imports.

`LANGUAGES` maps a language code to its tables. A preset installs in a language by taking its words from
these tables: category names, field labels, checklist lines, clause title and body, unit and customer words.
Anything missing falls back to the English text, so a new language can be added one table at a time.
`PRESETS` holds per-preset overrides (name, words, deposit, extra clauses) keyed by the preset key; the 20
entries for Arabic are the Egypt variants of existing presets (F268).
"""

from frappe_rental.rental.presets.loader import load_json, tuplify

_AR = load_json("i18n_ar")
AR_CATEGORIES = _AR["AR_CATEGORIES"]
AR_CUSTOMERS = _AR["AR_CUSTOMERS"]
AR_UNITS = _AR["AR_UNITS"]
AR_FIELDS = tuplify(_AR["AR_FIELDS"])
AR_CHECKS = tuplify(_AR["AR_CHECKS"])
AR_CLAUSES = tuplify(_AR["AR_CLAUSES"])


from frappe_rental.rental.presets import egypt as _egypt  # noqa: E402

AR_CATEGORIES.update({k: v[0] for k, v in _egypt.CATEGORIES.items()})
AR_UNITS.update(_egypt.UNITS)

LANGUAGES = {
	"ar": {
		"categories": AR_CATEGORIES,
		"customers": AR_CUSTOMERS,
		"units": AR_UNITS,
		"fields": AR_FIELDS,
		"checks": AR_CHECKS,
		"clauses": AR_CLAUSES,
		"deposit_rule": "عربون {0}%",
		"terms_suffix": "شروط {0}",
	}
}

# Egypt variants of existing presets (F268): Arabic name, local words, deposit and extra local clauses.
# extra_clauses are (title, category, body) rows added to the terms after the shared clauses.
PRESETS = {"ar": tuplify(_AR["PRESETS_AR"])}


def _egypt_presets():
	from frappe_rental.rental.presets import industries as data

	taken = {_egypt.key(r[0]) for r in data.INDUSTRIES if r[0] not in {x[0] for x in _egypt.rows()}}
	for en, ar, _cat, archetype, unit in _egypt.rows(taken):
		dunit, _customer = _egypt.DEFAULT_WORDS[archetype]
		PRESETS["ar"][_egypt.key(en)] = {"name": ar, "unit": AR_UNITS[unit or dunit]}


_egypt_presets()
