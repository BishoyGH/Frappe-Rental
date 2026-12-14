#!/usr/bin/env python3
"""Fail when the built SPA outgrows its budget (F190).

Run after ``cd frontend && yarn build``. Every JS file in the build is gzipped and measured against
``ci/bundle-budget.json``: the entry chunk (``index-*.js``), shared library chunks (``*.vue_vue_type_*`` and
other vendor chunks) and page chunks (everything else, one per lazily loaded route). A page that grows past the
page budget should be split or its heavy parts loaded on demand. Usage: ``python3 scripts/bundle_budget.py [dist]``.
"""

import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIST = ROOT / "frappe_rental/public/frontend/assets"


def classify(name: str) -> str:
	if re.match(r"index-[\w-]+\.js$", name):
		return "entry_gzip_kb"
	if "vue_vue_type" in name or re.match(r"(vendor|lib|Dropdown)", name):
		return "shared_chunk_gzip_kb"
	return "page_chunk_gzip_kb"


def measure(dist: Path) -> list[tuple[str, str, float]]:
	rows = []
	for path in sorted(dist.glob("*.js")):
		rows.append((path.name, classify(path.name), len(gzip.compress(path.read_bytes())) / 1024))
	return rows


def check(rows, budget: dict) -> list[str]:
	return [
		f"{name}: {kb:.1f} kB gzip is over the {kind} budget of {budget[kind]} kB"
		for name, kind, kb in rows
		if kb > budget[kind]
	]


def main(argv: list[str]) -> int:
	dist = Path(argv[1]) if len(argv) > 1 else DEFAULT_DIST
	if not dist.is_dir():
		print(f"No build at {dist}. Run `cd frontend && yarn build` first.", file=sys.stderr)
		return 2
	budget = json.loads((ROOT / "ci/bundle-budget.json").read_text())
	rows = measure(dist)
	if not rows:
		print("The build has no JS files.", file=sys.stderr)
		return 2
	problems = check(rows, budget)
	for line in problems:
		print(line, file=sys.stderr)
	biggest = max(rows, key=lambda r: r[2])
	print(
		f"{len(rows)} JS files, largest {biggest[0]} at {biggest[2]:.1f} kB gzip; {len(problems)} over budget"
	)
	return 1 if problems else 0


if __name__ == "__main__":
	sys.exit(main(sys.argv))
