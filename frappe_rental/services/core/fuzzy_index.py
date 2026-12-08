"""Search index with fast fuzzy match (F184) behind the staff search box.

``global_search`` finds exact fragments with ``like``. This index finds what a typed name probably meant:
"toyta corola" for "Toyota Corolla", "ahmed" for "Ahmad", Arabic spellings that differ only in alef forms,
hamza, ya/alef-maqsura, ta-marbuta or diacritics.

How it works: for each searched DocType the newest ``MAX_ROWS`` records are turned into a normalised text and
an inverted index of 3-letter grams (gram -> record numbers). A query takes the records that share the most
grams with it (a few hundred at most, however large the table), then scores those with a real edit-similarity
per word and keeps the ones above ``MIN_SCORE``. The index lives in memory per worker, is checked against a
Redis generation counter that every save or delete of an indexed record bumps, and is rebuilt lazily, at most
once per ``MIN_REBUILD`` seconds per DocType (so a busy booking table does not force a rebuild per keystroke).

The index holds names only and is shared by all users: the caller must read the records back through
``frappe.get_list`` so each user still sees only what their permissions allow.
"""

import time
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher

import frappe

MAX_ROWS = 20000
MIN_REBUILD = 30
MIN_SCORE = 0.6
CANDIDATES = 200
MIN_QUERY = 3
_GEN = "rental_fuzzy_gen"
_MEMO: dict[tuple[str, str], dict] = {}

_ARABIC = str.maketrans(
	{"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي", "ـ": None}
)


def normalise(text) -> str:
	"""Lower case, no accents or Arabic diacritics, Arabic letter variants merged, punctuation as spaces."""
	text = unicodedata.normalize("NFKD", str(text or "")).casefold().translate(_ARABIC)
	text = "".join(c for c in text if not unicodedata.combining(c))
	return " ".join("".join(c if c.isalnum() else " " for c in text).split())


def grams(word: str) -> set[str]:
	padded = f"  {word} "
	return {padded[i : i + 3] for i in range(len(padded) - 2)}


def _gen_key() -> str:
	return frappe.cache.make_key(_GEN)


def generation() -> int:
	try:
		return int(frappe.cache.get(_gen_key()) or 0)
	except Exception:
		return 0


def bump(doc=None, method=None) -> None:
	"""Doc event handler: something searchable changed."""
	try:
		frappe.cache.incr(_gen_key())
	except Exception:
		pass  # a missed bump only delays a refresh until the next rebuild window


def _build(doctype: str, fields: tuple[str, ...]) -> dict:
	meta = frappe.get_meta(doctype)
	use = [f for f in fields if f == "name" or meta.has_field(f)]
	rows = frappe.get_all(doctype, fields=use, order_by="modified desc", limit=MAX_ROWS)
	names, texts, postings = [], [], defaultdict(list)
	for i, row in enumerate(rows):
		text = normalise(" ".join(str(row.get(f) or "") for f in use))
		names.append(row.name)
		texts.append(text.split())
		for word in set(text.split()):
			for g in grams(word):
				postings[g].append(i)
	return {"names": names, "words": texts, "postings": dict(postings)}


def _index(doctype: str, fields: tuple[str, ...]) -> dict:
	key = (frappe.local.site, doctype)
	memo = _MEMO.get(key)
	now, gen = time.monotonic(), generation()
	if memo and (memo["gen"] == gen or now - memo["at"] < MIN_REBUILD):
		return memo
	memo = {"gen": gen, "at": now, **_build(doctype, fields)}
	_MEMO[key] = memo
	return memo


def _word_score(query_word: str, words: list[str]) -> float:
	best = 0.0
	for w in words:
		if w.startswith(query_word):
			return 1.0
		best = max(best, SequenceMatcher(None, query_word, w).ratio())
	return best


def match(doctype: str, fields: tuple[str, ...], query: str, limit: int = 10) -> list[str]:
	"""Names of the records closest to ``query``, best first. Fewer than ``MIN_QUERY`` letters finds nothing."""
	q = normalise(query)
	if len(q.replace(" ", "")) < MIN_QUERY:
		return []
	idx = _index(doctype, fields)
	query_words = q.split()
	hits: Counter = Counter()
	for word in query_words:
		for g in grams(word):
			for i in idx["postings"].get(g, ()):
				hits[i] += 1
	scored = []
	for i, _count in hits.most_common(CANDIDATES):
		score = sum(_word_score(w, idx["words"][i]) for w in query_words) / len(query_words)
		if score >= MIN_SCORE:
			scored.append((score, idx["names"][i]))
	scored.sort(key=lambda s: (-s[0], s[1]))
	return [name for _score, name in scored[:limit]]


def reset() -> None:
	"""Forget the in-memory indexes (tests)."""
	_MEMO.clear()
