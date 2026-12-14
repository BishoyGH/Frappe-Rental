"""Photo gallery with video and 360 embeds (F075).

Staff paste a normal share link. ``embed_url`` turns it into the iframe address of an allowed host and refuses
anything else, so the public page can never be made to frame an arbitrary site. ``gallery_media`` builds the
list the item page shows: images first as given, with the embed address on video and 360 rows.
"""

import re
from urllib.parse import urlparse

import frappe
from frappe import _

_YOUTUBE = re.compile(r"^(?:www\.|m\.)?(?:youtube\.com|youtu\.be)$")
_YT_ID = re.compile(r"^[\w-]{6,20}$")
ALLOWED_HOSTS = ("player.vimeo.com", "www.youtube-nocookie.com", "my.matterport.com", "kuula.co")


def embed_url(url: str) -> str:
	parsed = urlparse((url or "").strip())
	if parsed.scheme != "https" or not parsed.hostname:
		frappe.throw(_("The embed URL must start with https://"))
	host = parsed.hostname.lower()
	if _YOUTUBE.match(host):
		if host.endswith("youtu.be"):
			vid = parsed.path.lstrip("/")
		elif parsed.path.startswith(("/embed/", "/shorts/")):
			vid = parsed.path.split("/")[2] if parsed.path.count("/") >= 2 else ""
		else:
			vid = (dict(p.split("=", 1) for p in parsed.query.split("&") if "=" in p)).get("v", "")
		if not _YT_ID.match(vid or ""):
			frappe.throw(_("Could not read the video id from this link"))
		return f"https://www.youtube-nocookie.com/embed/{vid}"
	if host == "vimeo.com":
		vid = parsed.path.strip("/").split("/")[0]
		if not vid.isdigit():
			frappe.throw(_("Could not read the video id from this link"))
		return f"https://player.vimeo.com/video/{vid}"
	if host in ALLOWED_HOSTS:
		return f"https://{host}{parsed.path}" + (f"?{parsed.query}" if parsed.query else "")
	frappe.throw(_("Videos and tours can be embedded from YouTube, Vimeo, Matterport or Kuula"))


def gallery_media(doc) -> list[dict]:
	out = []
	for row in doc.rental_images or []:
		if not row.image:
			continue
		kind = row.get("media_type") or "Image"
		out.append(
			{
				"type": kind,
				"image": row.image,
				"caption": row.caption,
				"embed_url": row.get("embed_url") if kind != "Image" else None,
			}
		)
	return out
