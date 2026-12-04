"""Clause library versions with change comparison (F237).

Every edit of a Rental Clause's title or text raises its ``version`` and keeps the text of the version it
replaced as a Rental Clause Version row (the current text lives on the clause). ``compare`` lines two versions
up as a plain-text diff for the staff screen. Signed contracts are unaffected: they keep their own snapshot.
"""

import difflib
import re

import frappe
from frappe import _
from frappe.utils import strip_html_tags

DOCTYPE = "Rental Clause Version"


def on_validate(doc) -> None:
	"""Controller hook: bump the version when the title or text changed."""
	if doc.is_new():
		doc.version = 1
		return
	before = doc.get_doc_before_save()
	if before and ((before.title or "") != (doc.title or "") or (before.body or "") != (doc.body or "")):
		doc.version = (before.version or 1) + 1


def on_update(doc) -> None:
	"""Controller hook: make sure the current and the replaced version are both kept."""
	before = doc.get_doc_before_save()
	if before and (before.get("version") or 1) != doc.version:
		_snapshot(before.name, before.get("version") or 1, before.title, before.body, before.modified_by)
	_snapshot(doc.name, doc.version or 1, doc.title, doc.body, frappe.session.user)


def _snapshot(clause, version, title, body, user) -> None:
	if frappe.db.exists(DOCTYPE, {"clause": clause, "version": version}):
		return
	row = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"clause": clause,
			"version": version,
			"title": title,
			"body": body,
			"changed_by": user,
		}
	)
	row.flags.ignore_permissions = True  # system record written by the clause's own save
	row.insert()


def versions(clause: str) -> list[dict]:
	if not frappe.has_permission("Rental Clause", "read", clause):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_all(
		DOCTYPE,
		filters={"clause": clause},
		fields=["version", "title", "changed_by", "creation"],
		order_by="version desc",
	)


def _text(body: str | None) -> list[str]:
	flat = re.sub(r"</(p|div|li|h\d)>|<br\s*/?>", "\n", body or "", flags=re.I)
	return [line.strip() for line in strip_html_tags(flat).splitlines() if line.strip()]


def compare(clause: str, old: int, new: int) -> dict:
	"""Line diff between two versions: [{op: same|add|remove, text}], plus whether anything changed."""
	if not frappe.has_permission("Rental Clause", "read", clause):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	rows = {}
	for v in (int(old), int(new)):
		row = frappe.db.get_value(DOCTYPE, {"clause": clause, "version": v}, ["title", "body"], as_dict=True)
		if not row:
			frappe.throw(_("Version {0} of this clause does not exist").format(v))
		rows[v] = row
	a, b = _text(rows[int(old)].body), _text(rows[int(new)].body)
	diff = []
	for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
		if tag == "equal":
			diff += [{"op": "same", "text": t} for t in a[i1:i2]]
			continue
		diff += [{"op": "remove", "text": t} for t in a[i1:i2]]
		diff += [{"op": "add", "text": t} for t in b[j1:j2]]
	return {
		"clause": clause,
		"old": int(old),
		"new": int(new),
		"title_changed": rows[int(old)].title != rows[int(new)].title,
		"changed": any(d["op"] != "same" for d in diff),
		"diff": diff,
	}
