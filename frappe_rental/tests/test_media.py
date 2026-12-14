"""Photo gallery with video and 360 embeds (F075)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_rental.services.core import media


class TestMedia(FrappeTestCase):
	def test_youtube_and_vimeo_links_become_embeds(self):
		self.assertEqual(
			media.embed_url("https://www.youtube.com/watch?v=abcDEF12345"),
			"https://www.youtube-nocookie.com/embed/abcDEF12345",
		)
		self.assertEqual(
			media.embed_url("https://youtu.be/abcDEF12345"),
			"https://www.youtube-nocookie.com/embed/abcDEF12345",
		)
		self.assertEqual(media.embed_url("https://vimeo.com/123456"), "https://player.vimeo.com/video/123456")
		self.assertEqual(
			media.embed_url("https://my.matterport.com/show/?m=abc"), "https://my.matterport.com/show/?m=abc"
		)

	def test_other_hosts_and_plain_http_refused(self):
		for bad in ("https://evil.example.com/x", "http://vimeo.com/1", "javascript:alert(1)", ""):
			with self.assertRaises(frappe.ValidationError):
				media.embed_url(bad)

	def test_gallery_media_lists_rows(self):
		doc = frappe._dict(
			rental_images=[
				frappe._dict(image="/files/a.jpg", caption="A", media_type="Image", embed_url=None),
				frappe._dict(
					image="/files/b.jpg", caption="Tour", media_type="Video", embed_url="https://vimeo.com/1"
				),
				frappe._dict(image=None, caption="", media_type="Image", embed_url=None),
			]
		)
		rows = media.gallery_media(doc)
		self.assertEqual([r["type"] for r in rows], ["Image", "Video"])
		self.assertIsNone(rows[0]["embed_url"])
		self.assertEqual(rows[1]["embed_url"], "https://vimeo.com/1")
