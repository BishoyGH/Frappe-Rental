"""List the compat shims (F207): each module under frappe_rental/compat with its docstring and test mentions.

``python scripts/compat_inventory.py`` prints a Markdown table, ``--check`` exits 1 when a compat module has no
docstring or is not mentioned in any test (CLAUDE.md: every shim has a docstring and a test).
"""

import ast
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMPAT = ROOT / "frappe_rental" / "compat"
TESTS = ROOT / "frappe_rental" / "tests"


def inventory() -> list[dict]:
	tests = "\n".join(p.read_text() for p in TESTS.glob("test_*.py"))
	rows = []
	for path in sorted(COMPAT.glob("*.py")):
		if path.name == "__init__.py":
			continue
		doc = ast.get_docstring(ast.parse(path.read_text())) or ""
		rows.append(
			{
				"module": path.stem,
				"summary": doc.splitlines()[0] if doc else "",
				"has_docstring": bool(doc),
				"tested": f"compat.{path.stem}" in tests or f"compat import {path.stem}" in tests,
			}
		)
	return rows


def render(rows: list[dict]) -> str:
	lines = ["| Module | Summary | Docstring | Tested |", "|---|---|---|---|"]
	for r in rows:
		lines.append(
			f"| {r['module']} | {r['summary']} | {'yes' if r['has_docstring'] else 'NO'} | "
			f"{'yes' if r['tested'] else 'NO'} |"
		)
	return "\n".join(lines)


if __name__ == "__main__":
	data = inventory()
	print(render(data))
	if "--check" in sys.argv and not all(r["has_docstring"] and r["tested"] for r in data):
		sys.exit(1)
