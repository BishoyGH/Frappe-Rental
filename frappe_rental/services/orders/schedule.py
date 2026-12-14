"""Billing schedule of a Rental Order (R043, R045).

One row per line and billing period. Rows that are no longer Planned are never touched; `rebuild` replaces
the Planned rows with what the lines now say, so it is safe to run after any edit and again every day.

- One-off: one row per line for the whole period (the price already quoted on the line).
- Recurring (Weekly, Monthly, Quarterly, Yearly): periods are counted from the line's start, so a rental that
  starts on the 31st keeps month-end billing. Each period is priced by the same engine as the quote, at the line's
  agreed rate. An open-ended order is planned one period ahead of today; the daily run extends it.
- A line supplied after signing (a request) has no rows until it is handed over; rent starts that day (R046).
"""

from datetime import date, datetime, timedelta

from dateutil.relativedelta import relativedelta
from frappe.utils import flt, get_datetime, getdate, nowdate

from frappe_rental.services.billing import billing_schedule
from frappe_rental.services.orders import items, quoting

RECURRING = ("Weekly", "Monthly", "Quarterly", "Yearly")
FROZEN = ("Invoiced", "Paid", "Credited", "Skipped")


def line_start(order, line) -> datetime | None:
	"""When rent starts for the line: its handover if it was supplied after signing, else the line or order start."""
	if line.request_status:
		return get_datetime(line.handed_over_on) if line.handed_over_on else None
	return get_datetime(line.from_datetime or order.start_datetime)


def line_end(order, line) -> datetime | None:
	end = line.to_datetime or order.end_datetime
	return get_datetime(end) if end else None


def _last_day(end: datetime, start: datetime) -> date:
	"""Inclusive last day of a period that ends at `end`: an end at or before the start's time of day
	(midnight, or exactly one month on) belongs to the day before."""
	return end.date() - timedelta(days=1) if end.time() <= start.time() else end.date()


def _period_end(start: date, frequency: str, count: int) -> date:
	"""Last day of the `count`-th full period counted from `start`."""
	if frequency == "Weekly":
		return start + timedelta(days=7 * count - 1)
	months = {"Monthly": 1, "Quarterly": 3, "Yearly": 12}[frequency]
	return start + relativedelta(months=months * count) - timedelta(days=1)


def _horizon(start: date, frequency: str, today: date) -> date:
	"""Last day to plan for an open-ended line: the full period that contains `today` plus the next one."""
	count = 1
	while _period_end(start, frequency, count) < today:
		count += 1
	return _period_end(start, frequency, count + 1)


def invoice_date(order, period_from: date, period_to: date, first: bool, confirmed_on: date) -> date:
	if order.billing_timing == "In arrears":
		return period_to
	if order.billing_timing == "At confirmation" and first:
		return confirmed_on
	return period_from


def _amount(
	order, line, card, frequency, p_from: datetime, p_to: datetime, weight: float, prec: int
) -> float:
	if card:
		result = quoting.quote_line(order, line, p_from, p_to, card, prec)
		return quoting.line_amount(result, prec)
	gross = flt(line.rate) * flt(line.qty) * weight
	return flt(gross * (1 - flt(line.discount_pct) / 100), prec)


def rows_for_line(order, line, today: date, confirmed_on: date, billed: set, prec: int) -> list[dict]:
	start = line_start(order, line)
	if not start:
		return []
	end = line_end(order, line)
	label = items.label(line)
	frequency = order.billing_frequency
	if frequency not in RECURRING:
		if not end:
			return []
		if str(start.date()) in billed:
			return []
		return [
			{
				"line": line.row_key,
				"description": f"{label}: {start.date()} - {_last_day(end, start)}",
				"period_from": start.date(),
				"period_to": _last_day(end, start),
				"invoice_date": invoice_date(order, start.date(), _last_day(end, start), True, confirmed_on),
				"amount": flt(line.amount, prec),
			}
		]
	card = quoting.card_for(order, line)
	first_day = start.date()
	last = _last_day(end, start) if end else _horizon(first_day, frequency, max(today, first_day))
	plan = {"frequency": frequency, "alignment": "Rental anniversary", "proration": "Daily pro-rata"}
	out = []
	for i, (p_from, p_to, weight) in enumerate(billing_schedule.periods(plan, first_day, last)):
		if str(p_from) in billed:
			continue
		from_dt = start if p_from == first_day else datetime.combine(p_from, start.time())
		to_dt = datetime.combine(p_to + timedelta(days=1), start.time())
		if end and to_dt > end:
			to_dt = end
		out.append(
			{
				"line": line.row_key,
				"description": f"{label}: {p_from} - {p_to}",
				"period_from": p_from,
				"period_to": p_to,
				"invoice_date": invoice_date(order, p_from, p_to, i == 0, confirmed_on),
				"amount": _amount(order, line, card, frequency, from_dt, to_dt, weight, prec),
			}
		)
	return out


def rebuild(order, today=None) -> None:
	"""Replace the Planned rows with what the lines now say. Frozen rows stay as they are. The caller saves."""
	today = getdate(order.flags.today or today or nowdate())
	prec = quoting.precision()
	confirmed_on = getdate(order.flags.get("confirmed_on") or today)
	frozen = [r for r in order.schedule if r.status in FROZEN]
	billed = {(r.line, str(r.period_from)) for r in frozen}
	planned = []
	for line in order.lines:
		mine = {p for (ln, p) in billed if ln == line.row_key}
		planned += rows_for_line(order, line, today, confirmed_on, mine, prec)
	existing = [r for r in order.schedule if r.status == "Planned"]
	if _same(existing, planned):
		return
	order.set("schedule", [])
	for row in frozen:
		order.append("schedule", {k: row.get(k) for k in _FIELDS})
	for row in planned:
		order.append("schedule", {**row, "status": "Planned"})


_FIELDS = (
	"line",
	"description",
	"period_from",
	"period_to",
	"invoice_date",
	"amount",
	"status",
	"sales_invoice",
)


def _same(existing, planned) -> bool:
	def key(row):
		return (
			row.get("line"),
			str(row.get("period_from")),
			str(row.get("invoice_date")),
			flt(row.get("amount")),
		)

	return sorted(map(key, existing)) == sorted(map(key, planned))
