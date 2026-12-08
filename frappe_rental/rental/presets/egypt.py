"""Egypt market presets (F265, F266, F267). Pure data, no Frappe imports.

Each row is one line, ``English name|Arabic name|archetype code|unit`` (unit optional: the archetype default is used).
`parse` turns a block into rows for `industries.INDUSTRIES` and the Arabic overrides for `i18n.PRESETS['ar']`.
Names collide with nothing: rows whose key already exists are skipped when the catalogue is built.
Church and community presets are rentals and subscriptions only: no member records, tithes, attendance or sacraments.
"""

from frappe_rental.rental.presets.loader import load_json, load_text, tuplify

_DATA = load_json("egypt")
CODES = _DATA["codes"]
# archetype -> (unit, customer): both are keys of the Arabic tables
DEFAULT_WORDS = tuplify(_DATA["default_words"])
# new unit words (English key -> Arabic) merged into AR_UNITS
UNITS = _DATA["units"]
# category -> (Arabic, icon); Arabic merged into AR_CATEGORIES, icon into icons.CATEGORY_ICONS
CATEGORIES = tuplify(_DATA["categories"])


def _blocks() -> tuple:
	"""`data/egypt.txt`: a `# Category` line, then one `English|Arabic|code|unit` row per line."""
	out, cat, lines = [], None, []
	for line in load_text("egypt.txt").splitlines():
		if line.startswith("# "):
			if cat:
				out.append((cat, "\n".join(lines)))
			cat, lines = line[2:].strip(), []
		else:
			lines.append(line)
	out.append((cat, "\n".join(lines)))
	return tuple(out)


def parse(category: str, block: str) -> list[tuple]:
	rows = []
	for line in block.strip().splitlines():
		parts = [p.strip() for p in line.split("|")]
		if len(parts) < 3:
			continue
		en, ar, code = parts[:3]
		unit = parts[3] if len(parts) > 3 and parts[3] else None
		rows.append((en, ar, category, CODES[code], unit))
	return rows


BLOCKS = _blocks()
# the three data batches: F265 first five blocks, F266 the next seven minus community, F267 community
BATCHES = {"F265": BLOCKS[:4], "F266": BLOCKS[4:11], "F267": BLOCKS[11:]}


def key(name: str) -> str:
	return name.lower().replace(" ", "_").replace("-", "_")


def rows(taken=()) -> list[tuple]:
	"""All Egypt rows, first occurrence wins; names already in `taken` (preset keys) are skipped."""
	seen, out = set(taken), []
	for _batch, blocks in BATCHES.items():
		for category, block in blocks:
			for row in parse(category, block):
				if key(row[0]) not in seen:
					seen.add(key(row[0]))
					out.append(row)
	return out


BLOCKS = _blocks()
BLOCKS = _blocks()
# the three data batches: F265 first five blocks, F266 the next seven minus community, F267 community
BATCHES = {"F265": BLOCKS[:4], "F266": BLOCKS[4:11], "F267": BLOCKS[11:]}
