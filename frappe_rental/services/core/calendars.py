"""Extra calendars (F259) and Coptic and Egyptian calendar events (F260): pure date maths plus thin Frappe wrappers.

Hijri uses the tabular (civil) Islamic calendar, which can differ from the sighted date by a day, so the staff app
shows the Umm al-Qura date from the browser instead; this server side value is for PDFs and emails. Coptic dates are
exact. Feast dates follow the Orthodox rule for Easter (Julian computus, converted to Gregorian for 1900 to 2099).
Dates a church or ministry announces differently can be corrected in Rental Settings "Calendar overrides".
"""

from datetime import date, timedelta

import frappe
from frappe import _
from frappe.utils import getdate

MODES = ("", "Hijri", "Coptic", "Both")
COPTIC_MONTHS = {
	"en": [
		"Thout",
		"Paopi",
		"Hathor",
		"Koiak",
		"Tobi",
		"Meshir",
		"Paremhat",
		"Paremoude",
		"Pashons",
		"Paoni",
		"Epip",
		"Mesori",
		"Nasie",
	],
	"ar": [
		"توت",
		"بابه",
		"هاتور",
		"كيهك",
		"طوبه",
		"أمشير",
		"برمهات",
		"برمودة",
		"بشنس",
		"بؤونة",
		"أبيب",
		"مسرى",
		"النسيء",
	],
}
HIJRI_MONTHS = {
	"en": [
		"Muharram",
		"Safar",
		"Rabi I",
		"Rabi II",
		"Jumada I",
		"Jumada II",
		"Rajab",
		"Shaaban",
		"Ramadan",
		"Shawwal",
		"Dhu al-Qadah",
		"Dhu al-Hijjah",
	],
	"ar": [
		"محرم",
		"صفر",
		"ربيع الأول",
		"ربيع الآخر",
		"جمادى الأولى",
		"جمادى الآخرة",
		"رجب",
		"شعبان",
		"رمضان",
		"شوال",
		"ذو القعدة",
		"ذو الحجة",
	],
}
_JDN_OFFSET = 1721425  # date.toordinal() + this = Julian day number
_COPTIC_EPOCH = 1825030
_ISLAMIC_EPOCH = 1948440


def _jdn(d: date) -> int:
	return d.toordinal() + _JDN_OFFSET


def coptic(d: date) -> tuple[int, int, int]:
	"""(year, month 1 to 13, day) in the Coptic calendar."""
	c = _jdn(d) - _COPTIC_EPOCH
	year = (4 * c + 1463) // 1461
	doy = c - (365 * (year - 1) + year // 4)
	return year, doy // 30 + 1, doy % 30 + 1


def hijri(d: date) -> tuple[int, int, int]:
	"""(year, month 1 to 12, day) in the tabular Islamic calendar."""
	left = _jdn(d) - _ISLAMIC_EPOCH + 10632
	cycle = (left - 1) // 10631
	left = left - 10631 * cycle + 354
	j = ((10985 - left) // 5316) * ((50 * left) // 17719) + (left // 5670) * ((43 * left) // 15238)
	left = left - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
	month = (24 * left) // 709
	return 30 * cycle + j - 30, month, left - (709 * month) // 24


def label(d, mode: str = "Both", lang: str = "en") -> str:
	"""The extra calendar date(s) as text, empty when ``mode`` is empty."""
	d = getdate(d)
	key = "ar" if (lang or "en").startswith("ar") else "en"
	parts = []
	if mode in ("Coptic", "Both"):
		y, m, day = coptic(d)
		parts.append(f"{day} {COPTIC_MONTHS[key][m - 1]} {y}")
	if mode in ("Hijri", "Both"):
		y, m, day = hijri(d)
		parts.append(f"{day} {HIJRI_MONTHS[key][m - 1]} {y}")
	return " / ".join(parts)


def date_with_calendar(d, mode: str | None = None, lang: str | None = None) -> str:
	"""Gregorian date plus the extra calendar chosen in Rental Settings (Jinja helper for PDFs and emails)."""
	d = getdate(d)
	mode = get_mode() if mode is None else mode
	extra = label(d, mode, lang or frappe.local.lang or "en")
	text = d.isoformat()
	return f"{text} ({extra})" if extra else text


def get_mode(user: str | None = None) -> str:
	from frappe_rental.services.core import user_prefs

	choice = (user_prefs.get(user) or {}).get("extra_calendar") if user != "Guest" else None
	if choice == "None":
		return ""
	if choice in MODES and choice:
		return choice
	return frappe.db.get_single_value("Rental Settings", "extra_calendar") or ""


# --- Coptic and Egyptian events (F260) ---------------------------------------------------------------


def orthodox_easter(year: int) -> date:
	a, b, c = year % 4, year % 7, year % 19
	d = (19 * c + 15) % 30
	e = (2 * a + 4 * b - d + 34) % 7
	total = d + e + 114
	julian = date(year, total // 31, total % 31 + 1)
	return julian + timedelta(days=13)  # Julian to Gregorian, valid 1900 to 2099


def _fixed(month: int, day: int):
	return lambda y: (date(y, month, day), date(y, month, day))


def _coptic_new_year(y: int):
	d = date(y, 9, 12 if (y + 1) % 4 == 0 else 11)  # 1 Thout is 12 Sept the year before a Gregorian leap year
	return d, d


def _from_easter(start: int, end: int):
	return lambda y: (orthodox_easter(y) + timedelta(days=start), orthodox_easter(y) + timedelta(days=end))


# key -> (kind, English name, Arabic name, dates(year) -> (from, to))
EVENTS = {
	"coptic_new_year": ("feast", "Coptic New Year (Nayrouz)", "عيد النيروز", _coptic_new_year),
	"nativity_fast": ("fast", "Nativity Fast", "صوم الميلاد", lambda y: (date(y - 1, 11, 25), date(y, 1, 6))),
	"coptic_christmas": ("feast", "Coptic Christmas", "عيد الميلاد المجيد", _fixed(1, 7)),
	"epiphany": ("feast", "Epiphany", "عيد الغطاس", _fixed(1, 19)),
	"nineveh_fast": (
		"fast",
		"Fast of Nineveh",
		"صوم يونان",
		lambda y: (_lent_start(y) - timedelta(days=14), _lent_start(y) - timedelta(days=12)),
	),
	"great_lent": (
		"fast",
		"Great Lent and Holy Week",
		"الصوم الكبير والأسبوع العظيم",
		lambda y: (_lent_start(y), orthodox_easter(y) - timedelta(days=1)),
	),
	"annunciation": ("feast", "Annunciation", "عيد البشارة", _fixed(4, 7)),
	"palm_sunday": ("feast", "Palm Sunday", "أحد الشعانين", _from_easter(-7, -7)),
	"good_friday": ("feast", "Good Friday", "الجمعة العظيمة", _from_easter(-2, -2)),
	"easter": ("feast", "Coptic Easter", "عيد القيامة المجيد", _from_easter(0, 0)),
	"sham_el_nessim": ("holiday", "Sham El-Nessim", "شم النسيم", _from_easter(1, 1)),
	"apostles_fast": (
		"fast",
		"Apostles' Fast",
		"صوم الرسل",
		lambda y: (orthodox_easter(y) + timedelta(days=50), date(y, 7, 11)),
	),
	"virgin_fast": (
		"fast",
		"Fast of the Virgin Mary",
		"صوم السيدة العذراء",
		lambda y: (date(y, 8, 7), date(y, 8, 21)),
	),
	"assumption": ("feast", "Feast of the Virgin's Assumption", "عيد صعود جسد السيدة العذراء", _fixed(8, 22)),
	"cross_feast": ("feast", "Feast of the Cross", "عيد الصليب", _fixed(9, 27)),
	"sinai_day": ("holiday", "Sinai Liberation Day", "عيد تحرير سيناء", _fixed(4, 25)),
	"labour_day": ("holiday", "Labour Day", "عيد العمال", _fixed(5, 1)),
	"june30": ("holiday", "30 June Revolution", "ثورة 30 يونيو", _fixed(6, 30)),
	"july23": ("holiday", "23 July Revolution", "ثورة 23 يوليو", _fixed(7, 23)),
	"armed_forces_day": ("holiday", "Armed Forces Day", "عيد القوات المسلحة", _fixed(10, 6)),
	"jan25": ("holiday", "25 January Revolution and Police Day", "ثورة 25 يناير وعيد الشرطة", _fixed(1, 25)),
	"school_term_1": (
		"term",
		"School term 1 (approximate)",
		"الفصل الدراسي الأول (تقريبي)",
		lambda y: (date(y, 9, 20), date(y + 1, 1, 15)),
	),
	"school_term_2": (
		"term",
		"School term 2 (approximate)",
		"الفصل الدراسي الثاني (تقريبي)",
		lambda y: (date(y, 2, 15), date(y, 6, 15)),
	),
}
KINDS = ("feast", "fast", "holiday", "term")


def _lent_start(year: int) -> date:
	"""Great Lent starts the Monday 55 days before Easter Sunday."""
	return orthodox_easter(year) - timedelta(days=55)


def parse_overrides(text: str | None) -> dict[tuple[str, int], tuple[date, date]]:
	"""Lines ``key year = YYYY-MM-DD`` or ``key year = YYYY-MM-DD..YYYY-MM-DD``; bad lines are an error."""
	out = {}
	for line in (text or "").splitlines():
		line = line.strip()
		if not line or line.startswith("#"):
			continue
		try:
			head, value = (x.strip() for x in line.split("=", 1))
			key, year = head.split()
			start, _sep, end = value.partition("..")
			out[(key, int(year))] = (getdate(start), getdate(end or start))
		except (ValueError, TypeError):
			frappe.throw(
				_(
					"Calendar overrides: cannot read the line “{0}”. Use: key year = 2027-04-30 or key year = 2027-02-01..2027-03-20"
				).format(line)
			)
		if key not in EVENTS:
			frappe.throw(_("Calendar overrides: unknown event {0}").format(key))
	return out


def events_for(year: int, kinds: list[str] | None = None, overrides: str | None = None) -> list[dict]:
	"""Events of one Gregorian year (a fast or term may start the year before), with overrides applied."""
	if not 1900 <= int(year) <= 2099:
		frappe.throw(_("Choose a year between 1900 and 2099"))
	year = int(year)
	if overrides is None:
		overrides = frappe.db.get_single_value("Rental Settings", "calendar_overrides")
	custom = parse_overrides(overrides)
	rows = []
	for key, (kind, en, ar, dates) in EVENTS.items():
		if kinds and kind not in kinds:
			continue
		start, end = custom.get((key, year)) or dates(year)
		rows.append(
			{
				"key": key,
				"kind": kind,
				"name": ar if (frappe.local.lang or "en").startswith("ar") else en,
				"name_en": en,
				"name_ar": ar,
				"from_date": start,
				"to_date": end,
				"overridden": (key, year) in custom,
			}
		)
	return sorted(rows, key=lambda r: (r["from_date"], r["key"]))


def import_as_seasons(year: int, kinds: list[str] | None = None) -> dict:
	"""One Rental Season per event; safe to run twice (existing names are skipped)."""
	from frappe_rental.services.core import seasons

	created, skipped = [], 0
	for ev in events_for(year, kinds):
		name = f"{ev['name']} {year}"
		if frappe.db.exists(seasons.DOCTYPE, name):
			skipped += 1
			continue
		created.append(
			seasons.save(
				{
					"season_name": name,
					"from_date": ev["from_date"],
					"to_date": ev["to_date"],
					"description": _("Calendar event {0}").format(ev["key"]),
				}
			)
		)
	return {"created": created, "skipped": skipped}


def block_closing_days(year: int, keys: list[str], units: list[str] | None = None) -> dict:
	"""Block units on the days of the chosen events (closing days). All units when none are named. Idempotent."""
	from frappe_rental.services.core import blocks

	chosen = [e for e in events_for(year) if e["key"] in set(keys or [])]
	if not chosen:
		frappe.throw(_("Choose at least one event"))
	units = units or frappe.get_all("Rental Unit", pluck="name", limit=1000)
	created, skipped, clashes = 0, 0, []
	for ev in chosen:
		start = f"{ev['from_date']} 00:00:00"
		end = f"{ev['to_date'] + timedelta(days=1)} 00:00:00"
		reason = f"{ev['name']} {year}"
		for unit in units:
			if frappe.db.exists(
				"Rental Block",
				{"rental_unit": unit, "from_datetime": start, "to_datetime": end, "notes": reason},
			):
				skipped += 1
				continue
			res = blocks.create(unit, "Other", start, end, reason)
			created += 1
			clashes.extend(res["clashes"])
	return {"created": created, "skipped": skipped, "clashes": clashes}
