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
