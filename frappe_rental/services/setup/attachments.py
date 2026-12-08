"""Private attachments on bookings, handovers and damage reports (F104). Staff upload a data URL; files stay private.

Also carries voice notes (F162, audio recordings) and annotated damage photos (F160, the marked-up image is
flattened to a PNG in the browser and uploaded like any photo; the untouched original can be uploaded too).
"""

import base64
import binascii
import re

import frappe
from frappe import _

MAX_BYTES = 5 * 1024 * 1024
MAX_PER_DOCUMENT = 20
TYPES = {
	"image/jpeg": "jpg",
	"image/png": "png",
	"application/pdf": "pdf",
	"text/plain": "txt",
	# voice notes (F162): what browsers' MediaRecorder produces
	"audio/webm": "webm",
	"audio/ogg": "ogg",
	"audio/mp4": "m4a",
	"audio/mpeg": "mp3",
}
DOCTYPES = (
	"Rental Booking",
	"Rental Handover",
	"Rental Damage Report",
	"Rental Housekeeping Task",
	"Rental Meter Reading",
)


def _safe_name(name: str, ext: str) -> str:
	stem = re.sub(r"[^\w.-]+", "_", (name or "file").rsplit(".", 1)[0]).strip("._")[:60] or "file"
	return f"{stem}.{ext}"


def add(doc, file_name: str, data_url: str) -> dict:
	if doc.doctype not in DOCTYPES:
		frappe.throw(_("Files cannot be attached to this document type"))
	# a recorder may add a codec parameter ("audio/webm;codecs=opus"); it is not part of the type
	match = re.fullmatch(r"data:([\w/+.-]+)(?:;[\w=.,+-]+)*;base64,([A-Za-z0-9+/=\s]+)", data_url or "")
	if not match or match.group(1) not in TYPES:
		frappe.throw(_("Upload a JPG, PNG, PDF, text or audio file"))
	try:
		content = base64.b64decode(match.group(2))
	except (binascii.Error, ValueError):
		frappe.throw(_("The file could not be read"))
	if not content or len(content) > MAX_BYTES:
		frappe.throw(_("The file must be under 5 MB"))
	if frappe.db.count("File", {"attached_to_doctype": doc.doctype, "attached_to_name": doc.name}) >= (
		MAX_PER_DOCUMENT
	):
		frappe.throw(_("A document can have at most {0} files").format(MAX_PER_DOCUMENT))
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": _safe_name(file_name, TYPES[match.group(1)]),
			"attached_to_doctype": doc.doctype,
			"attached_to_name": doc.name,
			"is_private": 1,
			"content": content,
		}
	).insert(ignore_permissions=True)  # permission to write the parent document was checked by the caller
	return {"name": file.name, "file_url": file.file_url, "file_name": file.file_name}


def listing(doc) -> list[dict]:
	return frappe.get_all(
		"File",
		filters={"attached_to_doctype": doc.doctype, "attached_to_name": doc.name},
		fields=["name", "file_name", "file_url", "file_size", "creation", "owner"],
		order_by="creation desc",
	)
