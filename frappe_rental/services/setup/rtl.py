"""Right-to-left output for PDFs and emails (F198).

Arabic, Hebrew, Persian and Urdu documents need ``dir="rtl"`` on their root, or punctuation, numbers and mixed
text land on the wrong side. ``wrap`` adds it for the current (or given) language and leaves other languages alone;
``mail`` and ``pdf`` are the two places the app should build output through, so every email and PDF inherits it.
Callers build the text inside ``customer_language.using(customer)`` so the words and the direction agree.
"""

import frappe
from frappe.utils import escape_html

RTL_LANGUAGES = {"ar", "he", "fa", "ur", "ps", "sd", "ug", "yi", "dv"}


def is_rtl(lang: str | None = None) -> bool:
	code = (lang or frappe.local.lang or "en").lower().replace("_", "-").split("-")[0]
	return code in RTL_LANGUAGES


def wrap(html: str, lang: str | None = None) -> str:
	"""The html in a right-to-left container when the language reads right to left."""
	if not is_rtl(lang):
		return html
	code = escape_html(lang or frappe.local.lang or "ar")
	return f'<div dir="rtl" lang="{code}" style="direction:rtl;text-align:right">{html}</div>'


def mail(recipients, subject: str, message: str, lang: str | None = None, **kw):
	"""``frappe.sendmail`` with the message wrapped for the language."""
	return frappe.sendmail(recipients=recipients, subject=subject, message=wrap(message, lang), **kw)


def pdf(html: str, lang: str | None = None) -> bytes:
	from frappe.utils.pdf import get_pdf

	return get_pdf(wrap(html, lang))
