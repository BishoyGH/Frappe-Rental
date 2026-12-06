"""Static accessibility lint for the Vue templates (F195, F197).

Catches the mistakes a screen reader or a keyboard user hits first:
  img-alt          <img> without alt
  button-name      <button> or frappe-ui <Button> with no text, label, aria-label or title (icon-only; a
                   tooltip is not a name)
  click-keyboard   @click on a non-interactive element (div, span, li, tr, td, p) without role and tabindex
                   (a handler that only stops propagation is fine)
                   A placeholder counts as a name for a FormControl: browsers expose it, though a visible label is better.
  input-label      <input>, <select>, <textarea>, <FormControl> with no aria-label, aria-labelledby, id, or wrapping <label>
  link-target      <a> without href, :href, to or :to
  tabindex-positive tabindex greater than 0 (breaks the natural tab order)
  autofocus        autofocus (jumps screen readers and keyboards unexpectedly)

    python scripts/a11y_lint.py [--baseline]    exit 1 on findings not listed in scripts/a11y_baseline.txt
`--baseline` rewrites the baseline from the current findings (use sparingly, with a reason in the PR).
Not a replacement for testing with a screen reader: e2e/quality-a11y.spec.js covers the booking flow by keyboard.
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "frontend" / "src"
BASELINE = pathlib.Path(__file__).with_name("a11y_baseline.txt")
TAG = re.compile(
	r"<(img|button|Button|FormControl|input|select|textarea|a|div|span|li|tr|td|p|label)\b((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>",
	re.S,
)
NONINTERACTIVE = {"div", "span", "li", "tr", "td", "p"}


def template_of(text: str) -> tuple[str, int]:
	m = re.search(r"<template>(.*)</template>\s*(?=<script|<style|$)", text, re.S)
	if not m:
		return "", 0
	return m.group(1), text[: m.start(1)].count("\n")


def has(attrs: str, *names: str) -> bool:
	return any(re.search(rf"(?:^|\s)(?::|v-bind:)?{re.escape(n)}(?=[\s=/>]|$)", attrs) for n in names)


def lint_text(text: str, name: str) -> list[str]:
	body, offset = template_of(text)
	out = []
	for m in TAG.finditer(body):
		tag, attrs = m.group(1), m.group(2)
		line = offset + body[: m.start()].count("\n") + 1
		where = f"{name}:{line}"
		if tag == "FormControl" and not has(attrs, "label", "aria-label", "aria-labelledby", "placeholder"):
			if not re.search(r'type="(checkbox|hidden)"', attrs):
				out.append(f"{where} input-label")
		if tag == "img" and not has(attrs, "alt"):
			out.append(f"{where} img-alt")
		if tag in {"button", "Button"} and not has(attrs, "aria-label", "aria-labelledby", "title", "label"):
			if attrs.rstrip().endswith("/"):
				out.append(f"{where} button-name")
				continue
			after = body[m.end() : m.end() + 600]
			closing = f"</{tag}>"
			inner = after.split(closing)[0] if closing in after else ""
			text_inside = re.sub(r"<[^>]+>", "", inner).strip()
			if not text_inside and "{{" not in inner:
				out.append(f"{where} button-name")
		stops_only = re.search(r"@click(?:\.stop)?=\"[^\"]*stopPropagation\(\)", attrs) or has(
			attrs, "@click.stop"
		)
		if (
			tag in NONINTERACTIVE
			and has(attrs, "@click", "v-on:click")
			and not stops_only
			and not (has(attrs, "role") and has(attrs, "tabindex"))
		):
			out.append(f"{where} click-keyboard")
		if (
			tag in {"input", "select", "textarea"}
			and not has(attrs, "aria-label", "aria-labelledby", "id", "type")
			and not has(attrs, "id")
		):
			out.append(f"{where} input-label")
		elif tag in {"input", "select", "textarea"} and not has(attrs, "aria-label", "aria-labelledby", "id"):
			if not re.search(r'type="(hidden|checkbox|radio)"', attrs) and not _inside_label(body, m.start()):
				out.append(f"{where} input-label")
		if tag == "a" and not has(attrs, "href", "to"):
			out.append(f"{where} link-target")
		tab = re.search(r"tabindex=\"(\d+)\"", attrs)
		if tab and int(tab.group(1)) > 0:
			out.append(f"{where} tabindex-positive")
		if has(attrs, "autofocus"):
			out.append(f"{where} autofocus")
	return out


def _inside_label(body: str, pos: int) -> bool:
	before = body[:pos]
	return before.rfind("<label") > before.rfind("</label>")


def findings() -> list[str]:
	out = []
	for path in sorted(SRC.rglob("*.vue")):
		out += lint_text(path.read_text(), str(path.relative_to(ROOT)))
	return out


def key(finding: str) -> str:
	"""Baseline entries ignore the line number, so edits above a known finding do not break the check."""
	file, rest = finding.split(":", 1)
	return f"{file} {rest.split(' ', 1)[1]}"


def main(argv=None) -> int:
	argv = sys.argv[1:] if argv is None else argv
	found = findings()
	if "--baseline" in argv:
		BASELINE.write_text("".join(sorted(f"{key(f)}\n" for f in found)))
		print(f"baseline written: {len(found)} findings")
		return 0
	known = BASELINE.read_text().splitlines() if BASELINE.exists() else []
	budget: dict[str, int] = {}
	for k in known:
		budget[k] = budget.get(k, 0) + 1
	new = []
	for f in found:
		k = key(f)
		if budget.get(k, 0) > 0:
			budget[k] -= 1
		else:
			new.append(f)
	for f in new:
		print(f)
	print(f"{len(found)} findings, {len(new)} new, {len(known)} in the baseline", file=sys.stderr)
	return 1 if new else 0


if __name__ == "__main__":
	sys.exit(main())
