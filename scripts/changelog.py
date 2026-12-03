"""Changelog from commit subjects (F210).

``python scripts/changelog.py [range]`` prints Markdown grouped by kind: ``F###:`` and ``T###:`` subjects are
features, everything else is listed under Other. Merge commits are skipped. Default range is the last tag to HEAD
(or all history when there is no tag).
"""

import re
import subprocess
import sys

ID = re.compile(r"^(?P<ids>[FT]\d+[A-Z]?(?:[, ]+[FT]\d+[A-Z]?)*):\s*(?P<text>.+)$")


def group(subjects: list[str]) -> dict[str, list[str]]:
	out: dict[str, list[str]] = {"Features": [], "Other": []}
	for s in subjects:
		s = s.strip()
		if not s or s.startswith("Merge "):
			continue
		m = ID.match(s)
		out["Features" if m else "Other"].append(f"{m['ids']}: {m['text']}" if m else s)
	return out


def render(subjects: list[str]) -> str:
	parts = []
	for title, items in group(subjects).items():
		if items:
			parts.append(f"## {title}\n" + "\n".join(f"- {i}" for i in items))
	return "\n\n".join(parts)


def main(argv: list[str]) -> str:
	rng = argv[0] if argv else None
	if not rng:
		tag = subprocess.run(
			["git", "describe", "--tags", "--abbrev=0"], capture_output=True, text=True, check=False
		).stdout.strip()
		rng = f"{tag}..HEAD" if tag else "HEAD"
	log = subprocess.run(
		["git", "log", "--no-merges", "--format=%s", rng], capture_output=True, text=True, check=True
	).stdout
	return render(log.splitlines())


if __name__ == "__main__":
	print(main(sys.argv[1:]))
