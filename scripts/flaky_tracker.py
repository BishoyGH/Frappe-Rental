#!/usr/bin/env python3
"""Flaky-test ledger (F209).

``record`` reads a test log on stdin, finds failed tests, and adds one line per failure to ``website/src/content/docs/reference/flaky.md`` with
the Frappe major and the date. A test that failed and then passed on a re-run of the same commit is flaky: record
the failed run's log with ``--rerun-passed``. ``report`` lists tests ordered by how often they were recorded, so
the worst offenders get fixed first. Test ids are read from three log shapes: Frappe/unittest (``FAIL: test_x
(module.Class.test_x)``), Playwright (``✘ ... › name``) and plain ``FAILED path::name`` lines.

    python3 scripts/flaky_tracker.py record 16 --rerun-passed < failed-run.log
    python3 scripts/flaky_tracker.py report
"""

import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

LEDGER = Path(__file__).resolve().parent.parent / "website/src/content/docs/reference/flaky.md"
HEADER = (
	"# Flaky tests\n\nWritten by `scripts/flaky_tracker.py`. One row per recorded failure that passed on re-run. "
	"Fix a test, then leave its rows as history.\n\n| Date | Major | Test |\n| --- | --- | --- |\n"
)
PATTERNS = (
	re.compile(r"^\s*(?:FAIL|ERROR):\s+(\S+)\s+\(([\w.]+)\)"),
	re.compile(r"^\s*(?:✘|×)\s+\d+\s+(.+?)(?:\s+\(\d+(?:\.\d+)?m?s\))?$"),
	re.compile(r"^\s*FAILED\s+(\S+)"),
)


def parse_failures(text: str) -> list[str]:
	found = []
	for line in text.splitlines():
		for pattern in PATTERNS:
			match = pattern.match(line)
			if match:
				groups = match.groups()
				found.append(groups[1] if len(groups) > 1 else groups[0])
				break
	return list(dict.fromkeys(found))


def rows(ledger: Path = LEDGER) -> list[tuple[str, str, str]]:
	if not ledger.exists():
		return []
	out = []
	for line in ledger.read_text().splitlines():
		cells = [c.strip() for c in line.strip("|").split("|")]
		if len(cells) == 3 and re.match(r"\d{4}-\d{2}-\d{2}$", cells[0]):
			out.append((cells[0], cells[1], cells[2]))
	return out


def record(major: str, text: str, ledger: Path = LEDGER, today: str | None = None) -> list[str]:
	failures = parse_failures(text)
	if not failures:
		return []
	current = rows(ledger)
	today = today or date.today().isoformat()
	new = [
		(today, str(major), name.replace("|", "/"))
		for name in failures
		if (today, str(major), name) not in current
	]
	body = "".join(f"| {d} | {m} | {n} |\n" for d, m, n in current + new)
	ledger.write_text(HEADER + body)
	return [n for _d, _m, n in new]


def report(ledger: Path = LEDGER, minimum: int = 1) -> list[tuple[str, int]]:
	counts = Counter(name for _d, _m, name in rows(ledger))
	return [(n, c) for n, c in counts.most_common() if c >= minimum]


def main(argv: list[str]) -> int:
	if len(argv) >= 2 and argv[1] == "report":
		for name, count in report():
			print(f"{count:3d}  {name}")
		return 0
	if len(argv) >= 3 and argv[1] == "record" and "--rerun-passed" in argv:
		added = record(argv[2], sys.stdin.read())
		print(f"{len(added)} flaky test(s) recorded")
		return 0
	print(__doc__, file=sys.stderr)
	return 2


if __name__ == "__main__":
	sys.exit(main(sys.argv))
