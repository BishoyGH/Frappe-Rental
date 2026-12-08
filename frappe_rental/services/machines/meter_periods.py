"""Contract allowance over a period, overage billing and reading reminders (F270, F271, F272, F274).

A contract with an allowance period (Monthly, Quarterly, Yearly) counts all use under it, not booking by booking:
the periods run from the contract start date. The allowance is pooled over all units or applies per unit, and
unused allowance can carry forward for a number of periods (oldest used first). Use above the allowance is
priced by the contract's tiers (or the flat overage rate), with a minimum charge when there is any extra, and
queued as one Overage Billable Event on the contract for each finished period. Running it again does not
double bill; if late readings change a period, a pending charge is updated and a higher total adds the
difference as a second charge. Only readings on the contract's own bookings count, so a unit rented out to
someone else between two bookings of the contract adds its use to the contract: give contract units to one
customer at a time. The daily job also warns staff near the limit (`meter_near_limit`) and when a reading is
overdue (`meter_reading_missed`).
"""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, date_diff, flt, getdate, nowdate

from frappe_rental.services.billing import billable_events
from frappe_rental.services.machines import metering
from frappe_rental.services.operations import events
from frappe_rental.services.setup import isolate, line_text

PERIOD_MONTHS = {"Monthly": 1, "Quarterly": 3, "Yearly": 12}
FREQUENCY_DAYS = {"Weekly": 7, "Monthly": 31, "Quarterly": 92}
MAX_LOOKBACK = 60


def unit_terms(doc) -> dict:
	"""F298: units whose allocation carries its own allowance or over-use rate, as {unit: (allowance, rate)}.
	A blank value falls back to the contract's own."""
	out = {}
	for a in doc.get("allocations") or []:
		if a.rental_unit and (flt(a.included_allowance) > 0 or flt(a.overage_rate) > 0):
			out[a.rental_unit] = (flt(a.included_allowance) or None, flt(a.overage_rate) or None)
	return out


def uses_periods(doc) -> bool:
	if (doc.get("allowance_period") or "Per booking") not in PERIOD_MONTHS:
		return False
	return flt(doc.included_allowance) > 0 or any(a[0] for a in unit_terms(doc).values())


def period_index(start, months: int, on) -> int:
	start, on = getdate(start), getdate(on)
	diff = (on.year - start.year) * 12 + on.month - start.month
	if on.day < start.day:
		diff -= 1
	return max(diff // months, 0)


def bounds(start, months: int, index: int):
	first = add_months(getdate(start), months * index)
	return first, add_days(add_months(getdate(start), months * (index + 1)), -1)


def _rows(contract: str) -> list:
	bookings = frappe.get_all(
		"Rental Booking", filters={"rental_contract": contract, "docstatus": 1}, pluck="name"
	)
	if not bookings:
		return []
	return frappe.get_all(
		metering.DOCTYPE,
		filters={"rental_booking": ["in", bookings]},
		fields=metering._fields(),
		order_by="read_on asc, creation asc",
	)


def _price(extra: float, tiers: list, rate: float, minimum: float) -> float:
	if extra <= 0:
		return 0.0
	if tiers:
		ordered = sorted(tiers, key=lambda t: flt(t.from_qty))
		amount = 0.0
		for i, t in enumerate(ordered):
			top = flt(ordered[i + 1].from_qty) if i + 1 < len(ordered) else float("inf")
			amount += max(0.0, min(extra, top) - flt(t.from_qty)) * flt(t.rate)
	else:
		amount = extra * flt(rate)
	return flt(max(amount, flt(minimum)), 2)


def _roll(base: float, uses: list[float], carry: bool, lasts: int) -> tuple[float, float]:
	"""Walk the periods in order. Returns (allowance of the last period including carry-over, extra use in it)."""
	buckets: list[list[float]] = []  # [remaining, periods left]
	allowance = extra = 0.0
	for use in uses:
		buckets = [[r, left - 1] for r, left in buckets if left > 0 and r > 0]
		carried = sum(r for r, _left in buckets)
		allowance = base + carried
		left_use = use
		for b in buckets:  # oldest first
			take = min(b[0], left_use)
			b[0] -= take
			left_use -= take
		fresh = min(base, left_use)
		left_use -= fresh
		extra = max(left_use, 0.0)
		if carry and lasts > 0:
			buckets.append([base - fresh, lasts])
	return flt(allowance, 3), flt(extra, 3)


def report(contract: str, on=None) -> dict:
	"""Use, allowance and extra of the contract's period that contains ``on`` (today by default)."""
	doc = frappe.get_doc("Rental Contract", contract)
	months = PERIOD_MONTHS.get(doc.allowance_period)
	if not months:
		frappe.throw(_("This contract counts its allowance per booking"))
	on = getdate(on or nowdate())
	idx = period_index(doc.start_date, months, on)
	start, end = bounds(doc.start_date, months, idx)
	rows = _rows(contract)
	srs = metering.series(rows, metering.limits_for(rows))
	per_unit_scope = doc.allowance_scope == "Per unit"
	first = max(0, idx - MAX_LOOKBACK)

	def uses(unit: str | None) -> tuple[list[float], dict]:
		out, detail = [], {"from": 0.0, "to": 0.0}
		for i in range(first, idx + 1):
			a, b = bounds(doc.start_date, months, i)
			used = lo = hi = 0.0
			for pts in srs.values():
				if unit and pts[0][3] != unit:
					continue
				u, f, t = metering.window_use(pts, f"{a} 00:00:00", f"{b} 23:59:59")
				used += u
				if i == idx:
					lo += f
					hi += t
			out.append(used)
			if i == idx:
				detail = {"from": flt(lo, 3), "to": flt(hi, 3)}
		return out, detail

	carry, lasts = bool(doc.carry_over), int(doc.carry_expiry_periods or 0)
	terms = unit_terms(doc)
	price_each = bool(terms) or (per_unit_scope and (doc.get("invoice_layout") or "Standard") != "Standard")
	units = sorted({p[0][3] for p in srs.values()}) if (per_unit_scope or terms) else [None]
	tiers = doc.get("overage_tiers") or []
	allowance = extra = used = lo = hi = priced = 0.0
	by_unit = []
	for unit in units or [None]:
		series_, d = uses(unit)
		own_allowance, own_rate = terms.get(unit, (None, None))
		base = own_allowance or flt(doc.included_allowance)
		rate = own_rate or flt(doc.overage_rate)
		a, x = _roll(base, series_, carry, lasts)
		allowance += a
		extra += x
		used += series_[-1]
		lo += d["from"]
		hi += d["to"]
		if unit:
			cost = _price(x, [] if own_rate else tiers, rate, doc.minimum_charge) if price_each else 0.0
			priced += cost
			by_unit.append(
				{
					"unit": unit,
					"used": flt(series_[-1], 3),
					"allowance": a,
					"extra": x,
					"rate": rate,
					"amount": cost,
					"from_reading": flt(d["from"], 3),
					"to_reading": flt(d["to"], 3),
					"meter_unit": doc.allowance_unit,
				}
			)
	if (per_unit_scope or terms) and not units:
		allowance = flt(doc.included_allowance)
	amount = priced if price_each else _price(extra, tiers, doc.overage_rate, doc.minimum_charge)
	percent = flt(used / allowance * 100, 1) if allowance else 0.0
	return {
		"contract": contract,
		"customer": doc.customer,
		"currency": doc.currency,
		"period": doc.allowance_period,
		"scope": doc.allowance_scope,
		"start": start,
		"end": end,
		"meter_unit": doc.allowance_unit,
		"used": flt(used, 3),
		"allowance": flt(allowance, 3),
		"extra": flt(extra, 3),
		"percent": percent,
		"near_limit": bool(allowance) and percent >= flt(doc.alert_percent or 80),
		"from_reading": flt(lo, 3),
		"to_reading": flt(hi, 3),
		"amount": amount,
		"rate": flt(doc.overage_rate),
		"price_each": price_each,
		"units": by_unit,
	}


def _description(contract: str, r: dict, unit: str | None = None, row: dict | None = None) -> str:
	"""The line text of an over-use charge: the contract's, type's or Settings' template, else the built-in wording."""
	row = row or r
	doc = frappe.get_doc("Rental Contract", contract)
	template = line_text.template_for("overage", contract, doc.rental_type)
	if template:
		ctx = line_text.overage_context(
			doc, {**row, "start": r["start"], "end": r["end"], "meter_unit": r["meter_unit"]}, unit
		)
		return line_text.render(template, ctx)[:600]
	text = _("Meter use {0} to {1}: {2} to {3} {4}, allowance {5}, extra {6}").format(
		r["start"],
		r["end"],
		row["from_reading"],
		row["to_reading"],
		r["meter_unit"] or "",
		row["allowance"],
		row["extra"],
	)
	return (f"{unit}: {text}" if unit else text)[:140]


def _queue(contract: str, end, unit: str | None, amount: float, description: str) -> str | None:
	"""Queue one over-use charge for a finished period, or fix it up. Safe to run twice (see the module note)."""
	filters = {"rental_contract": contract, "event_type": "Overage", "event_date": end}
	if unit:
		filters["rental_unit"] = unit
	else:
		filters["rental_unit"] = ["is", "not set"]
	existing = frappe.get_all(billable_events.DOCTYPE, filters=filters, fields=["name", "amount", "status"])
	if not existing:
		return billable_events.add(
			None, "Overage", amount, description, event_date=end, contract=contract, rental_unit=unit
		)
	billed = sum(flt(e.amount) for e in existing)
	if len(existing) == 1 and existing[0].status == "Pending":
		if abs(billed - amount) > 0.005:
			frappe.db.set_value(
				billable_events.DOCTYPE, existing[0].name, {"amount": amount, "description": description}
			)
		return existing[0].name
	if amount - billed > 0.005:
		return billable_events.add(
			None, "Overage", amount - billed, description, event_date=end, contract=contract, rental_unit=unit
		)
	return existing[0].name


def bill_period(contract: str, on) -> str | None:
	"""Queue the over-use of the period containing ``on``: one charge for the contract, or one per machine when
	machines are priced on their own or the contract invoices per machine. Returns the first charge."""
	r = report(contract, on)
	if r["amount"] <= 0:
		return None
	if r["price_each"]:
		made = [
			_queue(contract, r["end"], u["unit"], u["amount"], _description(contract, r, u["unit"], u))
			for u in r["units"]
			if u["amount"] > 0
		]
		return made[0] if made else None
	return _queue(contract, r["end"], None, r["amount"], _description(contract, r))


def contracts_with_periods() -> list[str]:
	return [
		name
		for name in frappe.get_all(
			"Rental Contract",
			filters={"status": ["in", ["Active", "Ending"]], "allowance_period": ["in", list(PERIOD_MONTHS)]},
			pluck="name",
		)
		if uses_periods(frappe.get_doc("Rental Contract", name))
	]


def run(today=None) -> dict:
	"""Daily: bill the last two finished periods and warn about contracts near their limit."""
	today = getdate(today or nowdate())
	billed = warned = 0
	for name in contracts_with_periods():
		ok, r = isolate.call(f"meter periods {name}", _run_contract, name, today)
		if ok:
			billed += r[0]
			warned += r[1]
	return {"billed": billed, "warned": warned}


def _run_contract(name: str, today) -> tuple[int, int]:
	doc = frappe.get_doc("Rental Contract", name)
	months = PERIOD_MONTHS[doc.allowance_period]
	idx = period_index(doc.start_date, months, today)
	billed = warned = 0
	for i in (idx - 1, idx - 2):
		if i >= 0 and bill_period(name, bounds(doc.start_date, months, i)[0]):
			billed += 1
	cur = report(name, today)
	if cur["near_limit"] and events.emit(
		"meter_near_limit",
		doc,
		key=str(cur["start"]),
		extra={"used": cur["used"], "allowance": cur["allowance"]},
	):
		warned += 1
	return billed, warned


def missed_readings(today=None) -> list[dict]:
	"""Meters on units of live bookings under a contract with a reading schedule that are overdue."""
	today = getdate(today or nowdate())
	out = []
	for c in frappe.get_all(
		"Rental Contract",
		filters={"status": ["in", ["Active", "Ending"]], "reading_frequency": ["in", list(FREQUENCY_DAYS)]},
		fields=["name", "reading_frequency", "start_date"],
	):
		days = FREQUENCY_DAYS[c.reading_frequency]
		units = frappe.db.sql(
			"""select distinct l.rental_unit from `tabRental Booking Line` l join `tabRental Booking` b on b.name=l.parent
			where b.rental_contract=%s and b.docstatus=1 and b.status in ('Confirmed', 'Checked Out')""",
			c.name,
		)
		for (unit,) in units:
			for m in frappe.get_all(
				"Rental Meter", filters={"rental_unit": unit, "status": "Active"}, pluck="name"
			):
				last = metering.last_reading(m)
				since = getdate(last.read_on) if last else getdate(c.start_date)
				if date_diff(today, since) > days:
					out.append(
						{
							"contract": c.name,
							"meter": m,
							"unit": unit,
							"last": since,
							"days": date_diff(today, since),
						}
					)
	return out


def remind(today=None) -> int:
	fired = 0
	for row in missed_readings(today):
		doc = frappe.get_doc("Rental Contract", row["contract"])
		if events.emit("meter_reading_missed", doc, key=f"{row['meter']}:{row['last']}", extra=row):
			fired += 1
	return fired


def overview() -> list[dict]:
	"""One row per contract with a period allowance, for the Meters page."""
	out = []
	for name in contracts_with_periods():
		r = report(name)
		out.append(r)
	return sorted(out, key=lambda r: -r["percent"])


def portal_view(contract: str) -> dict | None:
	doc = frappe.get_doc("Rental Contract", contract)
	units = frappe.db.sql(
		"""select distinct l.rental_unit from `tabRental Booking Line` l join `tabRental Booking` b on b.name=l.parent
		where b.rental_contract=%s and b.docstatus=1 and b.status in ('Confirmed', 'Checked Out')""",
		contract,
	)
	meters = []
	for (unit,) in units:
		for m in frappe.get_all(
			"Rental Meter",
			filters={"rental_unit": unit, "status": "Active"},
			fields=["name", "meter_label", "meter_unit", "rental_unit"],
		):
			last = metering.last_reading(m.name)
			meters.append({**m, "last_reading": last and last.reading, "last_on": last and last.read_on})
	if not meters and not uses_periods(doc):
		return None
	usage = None
	if uses_periods(doc):
		r = report(contract)
		usage = {
			k: r[k]
			for k in (
				"start",
				"end",
				"used",
				"allowance",
				"extra",
				"percent",
				"near_limit",
				"meter_unit",
				"amount",
			)
		}
	return {"usage": usage, "meters": meters, "reading_frequency": doc.reading_frequency}
