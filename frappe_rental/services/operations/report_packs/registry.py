"""Registry primitives for the report packs: the REPORTS and KPIS tables and their decorators."""

from frappe.utils import flt

from frappe_rental.rental.presets.loader import load_json, tuplify

_DATA = load_json("report_packs")
GROUPS = tuplify(_DATA["GROUPS"])
SPECIAL = tuplify(_DATA["SPECIAL"])
CORE = _DATA["CORE"]
FILTERS_KEY = "rental_report_filters"
MAX_DAYS = 366
LIVE = ("Confirmed", "Checked Out", "Returned", "Closed")


# fieldname, label, type (Data, Int, Float, Currency, Date, Percent)
REPORTS: dict[str, dict] = {}
KPIS: dict[str, dict] = {}


def _col(*specs) -> list[dict]:
	return [{"key": k, "label": label, "type": t} for k, label, t in specs]


def report(key: str, pack: str, label: str, columns: list[dict], doctype: str = "Rental Booking", **extra):
	def wrap(fn):
		REPORTS[key] = {
			"key": key,
			"pack": pack,
			"label": label,
			"columns": columns,
			"doctype": doctype,
			"fn": fn,
			**extra,
		}
		return fn

	return wrap


def kpi(key: str, pack: str, label: str, doctype: str = "Rental Booking", kind: str = "number"):
	def wrap(fn):
		KPIS[key] = {"key": key, "pack": pack, "label": label, "doctype": doctype, "kind": kind, "fn": fn}
		return fn

	return wrap


# ---------------------------------------------------------------- helpers
def _in(types) -> tuple[str, dict]:
	"""SQL condition on ``b.rental_type`` for a pack scope."""
	if types is None:
		return "1=1", {}
	return "b.rental_type in %(types)s", {"types": tuple(types)}


def _pct(part, whole) -> float:
	return flt(part / whole * 100, 1) if whole else 0.0


def _days(start, end) -> int:
	return (end - start).days + 1
