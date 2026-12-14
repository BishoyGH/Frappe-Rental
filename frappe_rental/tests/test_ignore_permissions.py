"""A007: every ``ignore_permissions=True`` in app code carries a comment saying why it is safe.

The comment may sit on the statement, or on the line above its first line. Tests are exempt.
"""

import pathlib
import unittest

import frappe_rental

FLAG = "ignore_permissions=True"


class TestIgnorePermissionsDocumented(unittest.TestCase):
	def test_every_use_has_a_reason(self):
		root = pathlib.Path(frappe_rental.__file__).parent
		bare = []
		for path in sorted(root.rglob("*.py")):
			if "tests" in path.parts or path.name == "test_ignore_permissions.py":
				continue
			lines = path.read_text().split("\n")
			for i, line in enumerate(lines):
				if FLAG not in line or line.lstrip().startswith("#"):
					continue
				window = lines[max(0, i - 4) : i + 3]
				if not any("#" in w for w in window):
					bare.append(f"{path.relative_to(root)}:{i + 1}")
		self.assertEqual(bare, [], "ignore_permissions=True without a comment")


# E04: the reviewed places that may skip the permission check, with the number of uses. Every one is a
# system write (install, uninstall, bootstrap, cache or log rows) whose caller was already checked. A new use
# fails this test until someone reviews it and adds it here with a reason in the code.
REVIEWED = {
	"compat/erpnext.py": 1,
	"services/billing/price_audit.py": 1,
	"services/core/availability.py": 1,
	"services/core/location.py": 1,
	"services/core/rental_item.py": 1,
	"services/core/rental_type.py": 2,
	"services/operations/events.py": 1,
	"services/orders/items.py": 1,
	"services/orders/visits.py": 1,
	"services/setup/setup.py": 5,
	"services/setup/uninstall.py": 5,
}


class TestIgnorePermissionsReviewed(unittest.TestCase):
	def test_only_reviewed_files_use_it(self):
		root = pathlib.Path(frappe_rental.__file__).parent
		found = {}
		for path in sorted(root.rglob("*.py")):
			if "tests" in path.parts:
				continue
			count = sum(
				1
				for line in path.read_text().split("\n")
				if FLAG in line and not line.lstrip().startswith("#")
			)
			if count:
				found[str(path.relative_to(root))] = count
		self.assertEqual(found, REVIEWED)
