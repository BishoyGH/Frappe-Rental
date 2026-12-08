"""Translation management (F192): which strings of the app have no translation in a language.

Strings come from Vue ``__('...')``, Python ``_("...")`` and Jinja ``_('...')`` calls. Translations are read
from `frappe_rental/translations/<lang>.csv` plus Translation records (which `save` creates, so staff can
fill gaps without a code change). Frontend sources are scanned only when the `frontend/` folder is present
(a source checkout); an installed copy reports the Python and template strings.
"""

import csv
import pathlib
import re

import frappe
from frappe import _

APP = pathlib.Path(__file__).resolve().parent.parent.parent
ROOT = APP.parent
VUE = re.compile(r"""__\(\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"|`([^`$]*)`)""")
PY = re.compile(r"""\b_\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')""")
JINJA = re.compile(r"""\{\{\s*_\(\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")""")
LIMIT = 200


def _scan(path: pathlib.Path, pattern: re.Pattern) -> set[str]:
	found = set()
	for m in pattern.finditer(path.read_text(errors="ignore")):
		text = next(g for g in m.groups() if g is not None)
		found.add(bytes(text, "utf-8").decode("unicode_escape") if "\\" in text else text)
	return found


def messages() -> set[str]:
	out: set[str] = set()
	for path in APP.rglob("*.py"):
		if "tests" not in path.parts:
			out |= _scan(path, PY)
	if (APP / "www").exists():
		for path in (APP / "www").rglob("*.html"):
			out |= _scan(path, JINJA)
	src = ROOT / "frontend" / "src"
	if src.exists():
		for path in [*src.rglob("*.vue"), *src.rglob("*.js")]:
			if "node_modules" not in path.parts:
				out |= _scan(path, VUE)
	return out


def languages() -> list[str]:
	return sorted(p.stem for p in (APP / "translations").glob("*.csv"))


def csv_translated(lang: str) -> set[str]:
	path = APP / "translations" / f"{lang}.csv"
	if not path.exists():
		return set()
	with open(path, newline="") as f:
		return {row[0] for row in csv.reader(f) if len(row) >= 2 and row[1].strip()}


def translated(lang: str) -> set[str]:
	records = frappe.get_all("Translation", filters={"language": lang}, pluck="source_text")
	return csv_translated(lang) | set(records)


def report(lang: str, search: str | None = None, limit: int = LIMIT) -> dict:
	if lang not in languages():
		frappe.throw(_("No translation file for {0}").format(lang))
	every = messages()
	missing = sorted(every - translated(lang))
	if search:
		missing = [m for m in missing if search.lower() in m.lower()]
	total = len(every)
	return {
		"language": lang,
		"total": total,
		"missing_count": len(every - translated(lang)),
		"translated_pct": round(100 * (1 - len(every - translated(lang)) / total), 1) if total else 100,
		"missing": missing[: max(1, min(int(limit), 1000))],
		"shown_filtered": len(missing),
	}


def save(lang: str, source: str, text: str) -> str:
	"""Store one translation as a Translation record (idempotent: updates an existing one)."""
	source, text = (source or "").strip(), (text or "").strip()
	if lang not in languages():
		frappe.throw(_("No translation file for {0}").format(lang))
	if not source or not text:
		frappe.throw(_("Source text and translation are both required"))
	if source not in messages():
		frappe.throw(_("That text is not one of this app's strings"))
	name = frappe.db.get_value("Translation", {"language": lang, "source_text": source})
	if name:
		frappe.db.set_value("Translation", name, "translated_text", text)
		return name
	return (
		frappe.get_doc(
			{"doctype": "Translation", "language": lang, "source_text": source, "translated_text": text}
		)
		.insert()
		.name
	)
