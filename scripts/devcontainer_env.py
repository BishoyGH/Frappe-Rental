"""Write .devcontainer/.env from ci/versions.yml so docker compose uses the CI image tags (F205).

Uses the default development major (16, override with DEV_MAJOR). Runs on the host before the containers
start, so it only needs Python 3; PyYAML is optional (a tiny fallback reader handles the version file).
"""

import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def versions(major: str) -> dict:
	text = (ROOT / "ci" / "versions.yml").read_text()
	block = re.search(rf'^  "{major}":\n((?:    .*\n|\s*\n|\s*#.*\n)+)', text, re.M)
	if not block:
		raise SystemExit(f"major {major} not found in ci/versions.yml")
	out = {}
	for line in block.group(1).splitlines():
		m = re.match(r'^    (\w+): "?([^"#\s]+)"?', line)
		if m:
			out[m.group(1)] = m.group(2)
	return out


def render(major: str = "16") -> str:
	v = versions(major)
	return f"MARIADB_IMAGE={v['mariadb_image']}\nREDIS_VERSION={v['redis']}\nDEV_MAJOR={major}\n"


if __name__ == "__main__":
	(ROOT / ".devcontainer" / ".env").write_text(render(os.environ.get("DEV_MAJOR", "16")))
