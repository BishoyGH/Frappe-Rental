"""Embedded help with search (F216).

Articles are Markdown files in ``frappe_rental/help``; the first line is the title. Search scores whole words in the
title (heavily) and the body, so "import csv" finds the import article. Nothing leaves the server and no index is
stored: the handful of files is read on demand.
"""

import os
import re

import frappe
from frappe import _

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "help")
SLUG = re.compile(r"[a-z0-9-]{1,60}")
WORD = re.compile(r"[\w]+", re.UNICODE)


def _words(text: str) -> list[str]:
	return [w.lower() for w in WORD.findall(text or "")]


def articles() -> list[dict]:
	out = []
	for fname in sorted(os.listdir(DIR)):
		if not fname.endswith(".md"):
			continue
		with open(os.path.join(DIR, fname), encoding="utf-8") as f:
			text = f.read()
		first, _sep, body = text.partition("\n")
		out.append({"slug": fname[:-3], "title": first.lstrip("# ").strip(), "body": body.strip()})
	return out


def search(query: str, limit: int = 10) -> list[dict]:
	"""Articles ranked by matching words. An empty query lists every article."""
	words = list(dict.fromkeys(_words((query or "")[:200])))
	rows = articles()
	if not words:
		return [{"slug": a["slug"], "title": a["title"], "snippet": a["body"][:140]} for a in rows][:limit]
	scored = []
	for a in rows:
		title, body = set(_words(a["title"])), _words(a["body"])
		score = sum(5 for w in words if w in title) + sum(min(body.count(w), 3) for w in words)
		if score:
			scored.append((score, a))
	scored.sort(key=lambda p: (-p[0], p[1]["title"]))
	return [{"slug": a["slug"], "title": a["title"], "snippet": a["body"][:140]} for _s, a in scored[:limit]]


def article(slug: str) -> dict:
	if not isinstance(slug, str) or not SLUG.fullmatch(slug):
		frappe.throw(_("Unknown help article"), frappe.DoesNotExistError)
	for a in articles():
		if a["slug"] == slug:
			return {"slug": slug, "title": a["title"], "body": a["body"]}
	frappe.throw(_("Unknown help article"), frappe.DoesNotExistError)
