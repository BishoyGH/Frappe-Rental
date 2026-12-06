"""Embeddable booking widget (F079).

The widget is the public booking flow at ``/rental/embed`` inside an iframe, loaded by a one-line script.
Only the sites listed in Rental Settings "Websites that may embed the booking form" may frame it; every
other page keeps the browser's default of no framing from other sites.
"""

import frappe
from frappe import _
from frappe.utils import get_url

PATH = "/rental/embed"


def allowed_origins() -> list[str]:
	raw = frappe.db.get_single_value("Rental Settings", "embed_allowed_origins") or ""
	out = []
	for line in raw.replace(",", "\n").splitlines():
		line = line.strip().rstrip("/")
		if line.startswith(("https://", "http://")) and " " not in line and ";" not in line:
			out.append(line)
	return out


def frame_ancestors(origins: list[str]) -> str:
	return "frame-ancestors 'self'" + "".join(" " + o for o in origins)


def after_request(response, request):
	"""``after_request`` hook: let the listed sites frame the embed page and nothing else."""
	if not request.path.startswith(PATH):
		return
	response.headers.pop("X-Frame-Options", None)
	response.headers["Content-Security-Policy"] = frame_ancestors(allowed_origins())


def snippet(item: str | None = None) -> dict:
	if item and not frappe.db.exists("Rental Item", item):
		frappe.throw(_("Rental Item {0} not found").format(item))
	attr = f' data-item="{frappe.utils.escape_html(item)}"' if item else ""
	base = get_url()
	return {
		"script": f'<script src="{base}/assets/frappe_rental/js/rental_embed.js"{attr}></script>',
		"iframe": f'<iframe src="{base}/rental/embed{"?item=" + item if item else ""}" '
		'title="Book online" style="width:100%;min-height:600px;border:0"></iframe>',
		"allowed_origins": allowed_origins(),
	}


def save_origins(origins: str) -> dict:
	if not frappe.has_permission("Rental Settings", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	lines = [x.strip().rstrip("/") for x in (origins or "").replace(",", "\n").splitlines() if x.strip()]
	for line in lines:
		if not line.startswith(("https://", "http://")) or " " in line or ";" in line:
			frappe.throw(_("{0} is not a website address such as https://example.com").format(line))
	frappe.db.set_single_value("Rental Settings", "embed_allowed_origins", "\n".join(lines))
	return snippet()
