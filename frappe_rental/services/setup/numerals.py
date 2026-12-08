"""Digits: Western (0-9) or Arabic-Indic (٠-٩) in screens, emails and PDFs (F262).

The setting is Rental Settings `numerals` (empty = follow the language), and each person can override it
(user preference `numerals`). Stored values are never changed; only what is shown is converted.
"""

import frappe

MODES = ("Western", "Arabic-Indic")
ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
_TO_ARABIC = str.maketrans("0123456789", ARABIC_INDIC)
_TO_WESTERN = str.maketrans(ARABIC_INDIC + "۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)
RTL_LANGUAGES = ("ar",)


def get_mode(user: str | None = None, lang: str | None = None) -> str:
	"""The digits to show: the person's choice, else Rental Settings, else Arabic-Indic for Arabic, else Western."""
	from frappe_rental.services.core import user_prefs

	choice = (user_prefs.get(user) or {}).get("numerals") if user not in (None, "Guest") else None
	if choice in MODES:
		return choice
	setting = frappe.db.get_single_value("Rental Settings", "numerals")
	if setting in MODES:
		return setting
	code = (lang or frappe.local.lang or "en").replace("_", "-").split("-")[0].lower()
	return "Arabic-Indic" if code in RTL_LANGUAGES else "Western"


def convert(text, mode: str | None = None) -> str:
	"""``text`` with its digits in ``mode`` (the current default when omitted)."""
	mode = mode or get_mode()
	text = "" if text is None else str(text)
	return text.translate(_TO_ARABIC) if mode == "Arabic-Indic" else text.translate(_TO_WESTERN)


def show(text) -> str:
	"""Jinja helper for PDFs and emails: ``{{ show(doc.name) }}`` follows the user's numerals choice."""
	return convert(text)
