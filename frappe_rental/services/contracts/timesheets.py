"""Timesheet billing (F251, F254, F255, F256): rates, contract draw-down, approval and unbilled hours.

- Rate rules (F254) are rows of Rental Settings > Hourly rate rules. A row can name a contract, a
  provider (Rental Unit) and a rental type; the row with the most specific match wins (contract,
  then provider, then type, then a row naming none). A row sets the hourly rate, an overtime
  multiplier above N hours on one Timesheet, a minimum charge in hours, and a flat per-visit fee
  with optional included hours (extra hours are billed at the hourly rate). With no row, the rate
  typed on the Timesheet line is used.
- Draw-down (F251): when the booking is under a contract with a live Provider-time allocation, the
  submitted hours are first taken from that pool (`hours_logged`, counted apart from the booked hours
  that call-off bookings take from `capacity_used`) and only the hours above the remaining balance
  are billed. Each Timesheet is processed once (`rental_billed`); cancelling gives the hours back.
- Approval (F255): with Rental Settings > Timesheets need manager approval, Timesheets logged on the
  time entry screen stay Draft and Pending until a manager approves (which submits and bills them) or
  rejects them. Submitting one that is not approved is refused for everyone but managers.
- Unbilled hours (F256): submitted billable hours on a rental booking that were never processed
  after `unbilled_hours_days` days, with `bill_now` to fix them.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from frappe_rental.services.billing import billable_events

MANAGER_ROLES = ("Rental Manager", "Rental Admin", "System Manager")
LIVE = ("Reserved", "Active")


def is_manager(user: str | None = None) -> bool:
	return bool(set(frappe.get_roles(user or frappe.session.user)) & set(MANAGER_ROLES))


def approval_required() -> bool:
	return bool(cint(frappe.db.get_single_value("Rental Settings", "timesheet_approval_required")))


CONTRACT_KEY = "contract:"


def split_key(key: str) -> tuple[str | None, str | None]:
	"""(booking, contract) of a `rental_logs` key: a booking name, or `contract:<name>` for hours on a contract alone."""
	if key.startswith(CONTRACT_KEY):
		return None, key[len(CONTRACT_KEY) :]
	return key, None


def rental_logs(timesheet) -> dict:
	"""{rental booking (or `contract:<name>`): [billable time log rows]} of a Timesheet."""
	out = {}
	for log in timesheet.get("time_logs") or []:
		if not log.project:
			continue
		info = frappe.db.get_value(
			"Project", log.project, ["rental_booking", "rental_contract"], as_dict=True
		)
		key = info.rental_booking or (
			f"{CONTRACT_KEY}{info.rental_contract}" if info.rental_contract else None
		)
		if key:
			out.setdefault(key, []).append(log)
	return out


def provider_of(booking: str) -> str | None:
	units = frappe.get_all("Rental Booking Line", filters={"parent": booking}, pluck="rental_unit")
	units = [u for u in units if u]
	if not units:
		return None
	return frappe.db.get_value("Rental Unit", {"name": ["in", units], "unit_type": "Provider"}, "name")


# ---- rate rules (F254) -------------------------------------------------------------------------


def rate_rule(booking: str | None, provider: str | None = None, contract: str | None = None):
	"""The most specific rate rule for a booking (or, with no booking, a contract), or None."""
	if booking:
		info = frappe.db.get_value(
			"Rental Booking", booking, ["rental_contract", "rental_type"], as_dict=True
		)
		provider = provider or provider_of(booking)
	else:
		info = frappe._dict(
			rental_contract=contract,
			rental_type=frappe.db.get_value("Rental Contract", contract, "rental_type"),
		)
	best, best_score = None, -1
	for row in frappe.get_single("Rental Settings").get("timesheet_rates") or []:
		score = 0
		if row.rental_contract:
			if row.rental_contract != info.rental_contract:
				continue
			score += 4
		if row.provider:
			if row.provider != provider:
				continue
			score += 2
		if row.rental_type:
			if row.rental_type != info.rental_type:
				continue
			score += 1
		if score > best_score:
			best, best_score = row, score
	return best


def charge(hours, base_amount, rule=None, pooled=0.0) -> dict:
	"""Pure charge calculation. `base_amount` is the Timesheet's own amount for `hours`."""
	hours, pooled = flt(hours, 3), flt(pooled, 3)
	billable = max(0.0, hours - pooled)
	base_rate = flt(base_amount) / hours if hours else 0.0
	rate = flt(rule.hourly_rate) if rule and flt(rule.hourly_rate) else base_rate
	out = {"hours": billable, "rate": flt(rate, 2), "fee": 0.0, "amount": 0.0}
	if billable <= 0:
		return out
	if rule and flt(rule.visit_fee):
		extra = max(0.0, billable - flt(rule.visit_included_hours))
		out["fee"] = flt(rule.visit_fee, 2)
		out["amount"] = flt(out["fee"] + extra * rate, 2)
		return out
	paid = billable
	if rule and flt(rule.minimum_hours):
		paid = max(paid, flt(rule.minimum_hours))
	amount = paid * rate
	if rule and flt(rule.overtime_after_hours) > 0 and flt(rule.overtime_multiplier) > 1:
		amount += (
			max(0.0, billable - flt(rule.overtime_after_hours)) * rate * (flt(rule.overtime_multiplier) - 1)
		)
	out["amount"] = flt(amount, 2)
	return out


# ---- contract draw-down (F251) -----------------------------------------------------------------


def pool_row(booking: str | None, day, contract: str | None = None):
	"""The live Provider-time allocation of the booking's (or the given) contract that the hours draw on."""
	info = frappe._dict(rental_contract=contract, contract_allocation=None)
	if booking:
		info = frappe.db.get_value(
			"Rental Booking", booking, ["rental_contract", "contract_allocation"], as_dict=True
		)
	if not info.rental_contract:
		return None
	rows = frappe.get_all(
		"Rental Contract Allocation",
		filters={
			"parent": info.rental_contract,
			"parenttype": "Rental Contract",
			"allocation_type": "Provider time",
			"status": ["in", list(LIVE)],
		},
		fields=["name", "capacity", "hours_logged", "from_date", "to_date"],
		order_by="idx",
	)
	day = getdate(day)
	rows = [
		r
		for r in rows
		if (not r.from_date or getdate(r.from_date) <= day) and (not r.to_date or getdate(r.to_date) >= day)
	]
	rows.sort(key=lambda r: (r.name != info.contract_allocation, flt(r.capacity) - flt(r.hours_logged) <= 0))
	return rows[0] if rows else None


def balance(contract: str) -> list[dict]:
	"""Pools of a contract: capacity, hours drawn and remaining."""
	rows = frappe.get_all(
		"Rental Contract Allocation",
		filters={"parent": contract, "parenttype": "Rental Contract", "allocation_type": "Provider time"},
		fields=["name", "capacity", "hours_logged", "status", "site"],
		order_by="idx",
	)
	return [
		{**r, "remaining": flt(flt(r.capacity) - flt(r.hours_logged), 3)} for r in rows if r.status in LIVE
	]


def _draw(row_name: str, hours: float) -> float:
	"""Take up to `hours` from the pool under a row lock. Returns what was taken."""
	row = frappe.db.get_value(
		"Rental Contract Allocation", row_name, ["capacity", "hours_logged"], as_dict=True, for_update=True
	)
	take = max(0.0, min(flt(hours, 3), flt(row.capacity) - flt(row.hours_logged)))
	if take:
		frappe.db.set_value(
			"Rental Contract Allocation", row_name, "hours_logged", flt(flt(row.hours_logged) + take, 3)
		)
	return flt(take, 3)


# ---- billing -----------------------------------------------------------------------------------


def bill(timesheet) -> list[str]:
	"""Queue the billable amount of a submitted Timesheet as one Billable Event. Once per Timesheet."""
	if timesheet.docstatus != 1:
		return []
	events = frappe.get_all(
		billable_events.DOCTYPE,
		filters={"source_doctype": "Timesheet", "source_name": timesheet.name, "event_type": "Timesheet"},
		pluck="name",
	)
	if timesheet.get("rental_billed") or events:
		return events
	by_booking = rental_logs(timesheet)
	if len(by_booking) > 1:
		frappe.throw(_("Log hours for one rental booking per Timesheet"))
	out = []
	for key, logs in by_booking.items():
		booking, contract = split_key(key)
		logs = [log for log in logs if log.get("is_billable")]
		hours = sum(flt(log.get("billing_hours") or log.hours) for log in logs)
		base = sum(flt(log.billing_amount) for log in logs)
		if not hours:
			continue
		day = getdate(timesheet.get("end_date") or timesheet.get("start_date"))
		row = pool_row(booking, day, contract)
		drawn = _draw(row.name, hours) if row else 0.0
		provider = provider_of(booking) if booking else None
		provider_name = frappe.db.get_value("Rental Unit", provider, "unit_name") if provider else None
		calc = charge(hours, base, rate_rule(booking, provider, contract), drawn)
		if calc["amount"] > 0:
			out.append(
				billable_events.add(
					booking,
					"Timesheet",
					calc["amount"],
					_("Billable hours on {0}: {1} h at {2}").format(
						timesheet.name, calc["hours"], calc["rate"]
					)
					+ (f", {provider_name}" if provider_name else "")
					+ (" (" + _("{0} h from the contract allowance").format(drawn) + ")" if drawn else ""),
					source=timesheet,
					event_date=day,
					contract=contract,
					hours=calc["hours"],
					hourly_rate=calc["rate"],
					provider=provider,
				)
			)
		timesheet.db_set("rental_hours_drawn", drawn, update_modified=False)
	timesheet.db_set("rental_billed", 1, update_modified=False)
	return out


def hours_lines(bookings: list[str], contract: str | None = None) -> list[dict]:
	"""Billed hours of bookings (and of a contract logged without a booking), as the customer sees them (F257)."""
	if not bookings and not contract:
		return []
	fields = [
		"rental_booking",
		"rental_contract",
		"event_date",
		"hours",
		"hourly_rate",
		"provider",
		"amount",
		"currency",
		"status",
		"creation",
	]
	base = {"event_type": "Timesheet", "status": ["!=", "Cancelled"]}
	rows = []
	if bookings:
		rows += frappe.get_all(
			billable_events.DOCTYPE, filters={**base, "rental_booking": ["in", list(bookings)]}, fields=fields
		)
	if contract:
		rows += frappe.get_all(
			billable_events.DOCTYPE,
			filters={**base, "rental_contract": contract, "rental_booking": ["is", "not set"]},
			fields=fields,
		)
	rows.sort(key=lambda r: (str(r.event_date), str(r.creation)))
	for r in rows:
		r.pop("creation")
	names = {
		u: frappe.db.get_value("Rental Unit", u, "unit_name") or u
		for u in {r.provider for r in rows if r.provider}
	}
	return [{**r, "provider_name": names.get(r.provider), "invoiced": r.status == "Invoiced"} for r in rows]


def on_submit(doc, method=None) -> None:
	bill(doc)


def before_submit(doc, method=None) -> None:
	if not approval_required() or not rental_logs(doc):
		return
	if doc.get("rental_approval") == "Approved":
		return
	if not is_manager():
		frappe.throw(_("These hours need a manager's approval before they are submitted"))
	doc.rental_approval = "Approved"


def on_cancel(doc, method=None) -> None:
	"""Give drawn hours back and drop the queued charge; an invoiced charge blocks the cancel."""
	events = frappe.get_all(
		billable_events.DOCTYPE,
		filters={"source_doctype": "Timesheet", "source_name": doc.name, "status": ["!=", "Cancelled"]},
		fields=["name", "status"],
	)
	if any(e.status == "Invoiced" for e in events):
		frappe.throw(_("These hours are already invoiced"))
	for e in events:
		frappe.db.set_value(billable_events.DOCTYPE, e.name, "status", "Cancelled")
	drawn = flt(doc.get("rental_hours_drawn"))
	if drawn:
		for key in rental_logs(doc):
			booking, contract = split_key(key)
			row = pool_row(booking, getdate(doc.get("start_date") or nowdate()), contract)
			if row:
				frappe.db.set_value(
					"Rental Contract Allocation",
					row.name,
					"hours_logged",
					max(0.0, flt(flt(row.hours_logged) - drawn, 3)),
				)
	doc.db_set("rental_hours_drawn", 0, update_modified=False)


# ---- approval (F255) ---------------------------------------------------------------------------


def _need_manager() -> None:
	if not is_manager():
		frappe.throw(_("Only a manager can do this"), frappe.PermissionError)


def pending_approvals() -> list[dict]:
	_need_manager()
	rows = frappe.get_all(
		"Timesheet",
		filters={"docstatus": 0, "rental_approval": "Pending"},
		fields=["name", "owner", "employee", "start_date", "total_hours", "note"],
		order_by="creation asc",
	)
	for r in rows:
		ts = frappe.get_doc("Timesheet", r.name)
		bookings = list(rental_logs(ts))
		r["rental_booking"], r["rental_contract"] = split_key(bookings[0]) if bookings else (None, None)
		r["owner_name"] = frappe.db.get_value("User", r.owner, "full_name") or r.owner
	return rows


def approve(name: str) -> dict:
	_need_manager()
	doc = frappe.get_doc("Timesheet", name)
	if doc.docstatus != 0 or doc.get("rental_approval") != "Pending":
		frappe.throw(_("{0} is not waiting for approval").format(name))
	doc.rental_approval = "Approved"
	doc.flags.ignore_permissions = True  # the caller is a checked manager; providers cannot submit
	doc.submit()
	return {"name": doc.name, "status": "Approved"}


def reject(name: str, reason: str | None = None) -> dict:
	_need_manager()
	doc = frappe.get_doc("Timesheet", name)
	if doc.docstatus != 0 or doc.get("rental_approval") != "Pending":
		frappe.throw(_("{0} is not waiting for approval").format(name))
	frappe.db.set_value(
		"Timesheet", name, {"rental_approval": "Rejected", "rental_reject_reason": (reason or "")[:140]}
	)
	return {"name": name, "status": "Rejected"}


# ---- unbilled hours (F256) ---------------------------------------------------------------------


def unbilled_days() -> int:
	return cint(frappe.db.get_single_value("Rental Settings", "unbilled_hours_days") or 3)


def unbilled(days: int | None = None) -> list[dict]:
	"""Submitted billable hours on rental bookings that no Billable Event covers, older than `days`."""
	days = unbilled_days() if days is None else cint(days)
	cutoff = add_days(nowdate(), -days)
	rows = frappe.get_all(
		"Timesheet",
		filters={"docstatus": 1, "rental_billed": 0, "start_date": ["<=", cutoff]},
		fields=["name", "employee", "start_date", "total_billable_hours"],
		order_by="start_date asc",
		limit=500,
	)
	out = []
	for r in rows:
		ts = frappe.get_doc("Timesheet", r.name)
		bookings = list(rental_logs(ts))
		if not bookings or frappe.db.exists(
			billable_events.DOCTYPE, {"source_doctype": "Timesheet", "source_name": r.name}
		):
			continue
		booking, contract = split_key(bookings[0])
		out.append(
			{
				**r,
				"rental_booking": booking,
				"rental_contract": contract,
				"days": (getdate(nowdate()) - getdate(r.start_date)).days,
			}
		)
	return out


def bill_now(name: str) -> list[str]:
	"""Fix: process one unbilled Timesheet now. Safe to run twice."""
	_need_manager()
	doc = frappe.get_doc("Timesheet", name)
	return bill(doc)


# ---- rate rules screen (batch X leftover) -------------------------------------------------------

RULE_FIELDS = (
	"provider",
	"rental_type",
	"rental_contract",
	"hourly_rate",
	"overtime_after_hours",
	"overtime_multiplier",
	"minimum_hours",
	"visit_fee",
	"visit_included_hours",
)


def rate_rules() -> list[dict]:
	_need_manager()
	return [
		{f: row.get(f) for f in RULE_FIELDS}
		for row in frappe.get_single("Rental Settings").get("timesheet_rates") or []
	]


def save_rate_rules(rows: list[dict]) -> list[dict]:
	"""Replace the hourly rate rules. The most specific rule wins (contract, then provider, then type)."""
	_need_manager()
	clean = []
	for i, row in enumerate(rows or [], 1):
		values = {f: (row.get(f) or None) for f in RULE_FIELDS}
		for f in (
			"hourly_rate",
			"overtime_after_hours",
			"minimum_hours",
			"visit_fee",
			"visit_included_hours",
		):
			if flt(values[f]) < 0:
				frappe.throw(_("Row {0}: {1} cannot be negative").format(i, _(f.replace("_", " "))))
			values[f] = flt(values[f])
		values["overtime_multiplier"] = flt(row.get("overtime_multiplier")) or 1.5
		if not any(values[f] for f in ("hourly_rate", "visit_fee", "minimum_hours")):
			frappe.throw(_("Row {0}: give an hourly rate or a per-visit fee").format(i))
		clean.append(values)
	settings = frappe.get_single("Rental Settings")
	settings.set("timesheet_rates", clean)
	settings.flags.ignore_permissions = True  # a manager's rule edit; Rental Settings is admin only
	settings.save()
	return rate_rules()
