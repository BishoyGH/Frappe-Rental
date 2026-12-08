"""Regenerate docs/openapi.json and clients/typescript/rental-api.ts from the v1 API code (F149).

    python scripts/gen_openapi.py          # write both files
    python scripts/gen_openapi.py --check  # exit 1 when they are out of date

Needs Frappe importable (run it with the bench's Python); it does not need a site.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from frappe_rental.services.setup import openapi  # noqa: E402

if __name__ == "__main__":
	check = "--check" in sys.argv
	current = openapi.write_files(check=check)
	if check and not current:
		print(
			"docs/openapi.json or clients/typescript/rental-api.ts is out of date: run scripts/gen_openapi.py"
		)
		sys.exit(1)
	print("up to date" if current else "written")
