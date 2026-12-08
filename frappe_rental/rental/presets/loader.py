"""Loads the preset data files in `data/` (A025). Pure Python, no Frappe imports.

JSON has no tuples; the preset code and its tests expect tuples for rows, so arrays become tuples on load,
except under the keys in `keep`, which stay lists (checklist lines and extra clauses were lists).
"""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def tuplify(obj, keep=("clauses", "checks", "extra_clauses")):
	if isinstance(obj, dict):
		return {
			k: ([tuplify(x, keep) for x in v] if k in keep and isinstance(v, list) else tuplify(v, keep))
			for k, v in obj.items()
		}
	if isinstance(obj, list):
		return tuple(tuplify(x, keep) for x in obj)
	return obj


def load_json(name: str) -> dict:
	return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def load_text(name: str) -> str:
	return (DATA / name).read_text(encoding="utf-8")
