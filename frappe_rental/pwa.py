"""Serves the staff app's service worker at /rental/sw.js (F157).

A service worker can only control the path it is served from, and the built files live under /assets, so the
worker is served from /rental/ by a page renderer, with the header that allows that scope.
"""

from pathlib import Path

from frappe.website.page_renderers.base_renderer import BaseRenderer
from werkzeug.wrappers import Response

SW_PATH = "rental/sw.js"
SW_FILE = Path(__file__).resolve().parent / "templates" / "pwa" / "sw.js"


class ServiceWorkerRenderer(BaseRenderer):
	def can_render(self) -> bool:
		return self.path == SW_PATH

	def render(self) -> Response:
		response = Response(SW_FILE.read_text(encoding="utf-8"), mimetype="application/javascript")
		response.headers["Service-Worker-Allowed"] = "/rental/"
		response.headers["Cache-Control"] = "no-cache"
		return response
