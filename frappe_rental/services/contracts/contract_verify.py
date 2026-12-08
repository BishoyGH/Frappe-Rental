"""Signed, timestamped contract PDFs with a verification page (F176).

When staff countersign, the signed PDF is stamped: a verification code and the page address are printed on it with
the signing and countersigning times (UTC), the SHA-256 of the contract terms, and the PDF's own SHA-256 is stored on
the contract. Anyone holding the PDF can open ``/rental/verify/<contract>/<code>`` (or scan the code printed on it) to see who
signed and when, whether the stored file is still byte-for-byte the one signed, and, by dropping their copy on the page,
whether their copy is the same. The page shows names and times only, never the terms or the signature image.

The timestamp is the server's clock, not a third-party timestamping authority.
"""

import hashlib
import hmac
import secrets

import frappe
from frappe import _
from frappe.utils import get_url

DOCTYPE = "Rental Contract"


def sha256(data: bytes | str) -> str:
	if isinstance(data, str):
		data = data.encode()
	return hashlib.sha256(data).hexdigest()


def verify_url(doc) -> str:
	return get_url(f"/rental/verify/{doc.name}/{doc.verify_code}")


def prepare(doc) -> str:
	"""Give the contract its verification code (once)."""
	if not doc.verify_code:
		doc.db_set("verify_code", secrets.token_urlsafe(9), update_modified=False)
	return doc.verify_code


def footer_html(doc) -> str:
	esc = frappe.utils.escape_html
	return (
		f"<hr><h4>{_('Verification')}</h4>"
		f"<p>{_('Customer signed')}: {doc.signed_on} UTC<br>"
		f"{_('Countersigned')}: {doc.countersigned_on} UTC<br>"
		f"{_('Terms fingerprint (SHA-256)')}: <code>{sha256(doc.rendered_terms or '')}</code><br>"
		f"{_('Check this document at')}: {esc(verify_url(doc))}</p>"
	)


def stamp(doc, pdf: bytes) -> None:
	doc.db_set("signed_pdf_hash", sha256(pdf), update_modified=False)


def _stored_file_hash(doc) -> str | None:
	if not doc.signed_pdf:
		return None
	name = frappe.db.get_value("File", {"file_url": doc.signed_pdf, "attached_to_name": doc.name}, "name")
	if not name:
		return None
	try:
		return sha256(frappe.get_doc("File", name).get_content())
	except Exception:
		return None


def verify(contract: str, code: str, fingerprint: str | None = None) -> dict:
	"""Public check. A wrong code and an unknown contract give the same answer."""
	row = (
		frappe.db.get_value(
			DOCTYPE,
			contract,
			[
				"name",
				"verify_code",
				"signed_by",
				"signed_on",
				"countersigned_by",
				"countersigned_on",
				"signed_pdf_hash",
				"status",
			],
			as_dict=True,
		)
		if contract and code
		else None
	)
	if not row or not row.verify_code or not hmac.compare_digest(str(row.verify_code), str(code)):
		return {"valid": False}
	intact = _stored_file_hash(
		frappe._dict(name=row.name, signed_pdf=frappe.db.get_value(DOCTYPE, row.name, "signed_pdf"))
	)
	out = {
		"valid": True,
		"contract": row.name,
		"signed_by": row.signed_by,
		"signed_on": row.signed_on,
		"countersigned_on": row.countersigned_on,
		"status": row.status,
		"fingerprint": row.signed_pdf_hash,
		"stored_file_intact": bool(intact and intact == row.signed_pdf_hash),
	}
	if fingerprint:
		out["your_copy_matches"] = hmac.compare_digest(
			str(fingerprint).lower(), str(row.signed_pdf_hash or "")
		)
	return out
