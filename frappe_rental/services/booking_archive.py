"""Archive old bookings to a cold table (F183).

Rental Settings ``archive_after_days`` above zero turns on a daily job that moves finished bookings (Closed,
Cancelled, No Show) that ended that many days ago out of the live tables and into Rental Booking Archive: one
row per booking holding a JSON copy of the booking and of its Rental records (handovers, deposits, payments,
messages and so on, see ``WITH_BOOKING``). The live tables stay small, so lists, search and reports stay fast.

Invoices (F326): with Rental Settings ``archive_with_invoices`` on, a booking whose Sales Invoices are all paid
or cancelled and whose Sales Orders are completed, closed or cancelled is archived too. Those records stay where
they are (they are accounting records) and their names are kept in the archive row under ``kept``.

A booking is archived only when nothing else depends on it: any record that links to it and is not in
``WITH_BOOKING`` (an invoice, sales order, project, contract visit, cash entry, loyalty entry, referral, quote,
a later amendment...) keeps it live. Links are found from the DocType metadata, so a DocType added later blocks
archiving by default. Event log rows and attachments are not links and stay as they are.

Each booking is one unit of work (savepoint): a failure leaves it live. Running twice changes nothing, and a
crash between writing the archive row and deleting the live booking is finished by the next run. ``restore``
puts the booking and its records back exactly as they were. Availability rows of an archived booking are
dropped with it; they are in the past by definition.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, now_datetime

BOOKING, ARCHIVE = "Rental Booking", "Rental Booking Archive"
FINAL_STATUSES = ("Closed", "Cancelled", "No Show")
BATCH = 200
# Rental records stored in the archive row together with their booking.
WITH_BOOKING = (
	"Rental Booking Message",
	"Rental Damage Report",
	"Rental Handover",
	"Rental Issue",
	"Rental Meter Reading",
	"Rental Card Hold",
	"Rental Deposit",
	"Rental Payment",
	"Rental Billable Event",
	"Rental Stay Change",
	"Rental Visit Part",
	"Rental Payment Plan",
	"Rental Check In",
	"Rental Review",
	"Rental Time Request",
	"Rental Housekeeping Task",
	"Rental Waitlist Entry",
)
ROLES = {"Rental Admin", "System Manager"}
INVOICE_KINDS = {
	# DocType -> field and the values that mean it is settled
	"Sales Invoice": ("status", ("Paid", "Cancelled", "Return", "Credit Note Issued")),
	"Sales Order": ("status", ("Completed", "Closed", "Cancelled")),
}


def with_invoices_on() -> bool:
	return bool(cint(frappe.db.get_single_value("Rental Settings", "archive_with_invoices")))


def _settled(doctype: str, names: list[str]) -> bool:
	field, done = INVOICE_KINDS[doctype]
	return all(v in done for v in frappe.get_all(doctype, filters={"name": ["in", names]}, pluck=field))


def check_permission() -> None:
	if not ROLES & set(frappe.get_roles()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def link_fields() -> list[tuple[str, str]]:
	"""Every (DocType, field) that links to a booking: standard fields and custom fields."""
	rows = frappe.get_all(
		"DocField", filters={"fieldtype": "Link", "options": BOOKING}, fields=["parent", "fieldname"]
	)
	rows += frappe.get_all(
		"Custom Field",
		filters={"fieldtype": "Link", "options": BOOKING},
		fields=["dt as parent", "fieldname"],
	)
	return sorted({(r.parent, r.fieldname) for r in rows if r.parent != BOOKING or r.fieldname != "name"})


def kept_records(name: str) -> dict[str, list[str]]:
	"""Settled invoices and orders that stay in place while their booking is archived (setting on)."""
	out: dict[str, list[str]] = {}
	if not with_invoices_on():
		return out
	for doctype, field in link_fields():
		if doctype in INVOICE_KINDS and frappe.db.exists("DocType", doctype):
			names = frappe.get_all(doctype, filters={field: name}, pluck="name")
			if names and _settled(doctype, names):
				out.setdefault(doctype, []).extend(names)
	return out


def dependents(name: str) -> tuple[dict[str, list[str]], list[str]]:
	"""(records archived with the booking by DocType, DocTypes that block archiving)."""
	with_booking, blockers = {}, []
	kept = kept_records(name)
	for doctype, field in link_fields():
		if doctype == BOOKING:
			if frappe.db.exists(BOOKING, {field: name}):  # amended_from
				blockers.append(doctype)
			continue
		if not frappe.db.exists("DocType", doctype):
			continue
		names = frappe.get_all(doctype, filters={field: name}, pluck="name")
		if not names:
			continue
		if doctype in WITH_BOOKING:
			with_booking.setdefault(doctype, []).extend(names)
		elif doctype in kept and set(names) <= set(kept[doctype]):
			continue
		else:
			blockers.append(doctype)
	return with_booking, sorted(set(blockers))


def candidates(days: int, limit: int = BATCH) -> list[str]:
	cutoff = add_days(now_datetime(), -cint(days))
	return frappe.get_all(
		BOOKING,
		filters={"status": ["in", FINAL_STATUSES], "to_datetime": ["<", cutoff]},
		pluck="name",
		order_by="to_datetime asc",
		limit=limit,
	)


def _copy(doctype: str, name: str) -> dict:
	return frappe.get_doc(doctype, name).as_dict(convert_dates_to_str=True)


def keep_series(name: str) -> None:
	"""Deleting the newest record of a naming series lowers the series counter, which would hand its name out
	again (and clash with a later restore). Put the counter back to at least this record's number."""
	digits = len(name) - len(name.rstrip("0123456789"))
	if not digits:
		return
	key, number = name[: len(name) - digits], int(name[len(name) - digits :])
	row = frappe.db.sql("select `current` from `tabSeries` where name = %s", (key,))
	if row and row[0][0] < number:
		frappe.db.sql("update `tabSeries` set `current` = %s where name = %s", (number, key))


def archive_booking(name: str) -> str:
	"""Move one booking. Returns ``archived``, ``already`` (a copy existed, live row removed now) or the
	name of the first blocking DocType prefixed ``blocked:``."""
	frappe.db.get_value(BOOKING, name, "name", for_update=True)  # one archiver per booking
	have = frappe.db.exists(ARCHIVE, name)
	with_booking, blockers = dependents(name)
	if blockers and not have:
		return f"blocked:{blockers[0]}"
	if not have:
		doc = frappe.get_doc(BOOKING, name)
		payload = {
			"booking": doc.as_dict(convert_dates_to_str=True),
			"records": {dt: [_copy(dt, n) for n in names] for dt, names in with_booking.items()},
			"kept": kept_records(name),
		}
		frappe.get_doc(
			{
				"doctype": ARCHIVE,
				"booking": name,
				"customer": doc.customer,
				"status": doc.status,
				"rental_type": doc.rental_type,
				"from_datetime": doc.from_datetime,
				"to_datetime": doc.to_datetime,
				"grand_total": doc.grand_total,
				"currency": doc.currency,
				"archived_on": now_datetime(),
				"payload": frappe.as_json(payload, indent=None),
			}
		).insert(ignore_permissions=True)  # system job: the archive is written on behalf of the schedule
	# system job: the rows were copied into the archive above, so the live copies are removed on its behalf
	for doctype, names in with_booking.items():
		for n in names:
			frappe.delete_doc(doctype, n, force=True, ignore_permissions=True, delete_permanently=True)
			keep_series(n)
	# the booking itself goes last, after its archive copy was written
	frappe.delete_doc(BOOKING, name, force=True, ignore_permissions=True, delete_permanently=True)
	keep_series(name)
	return "already" if have else "archived"


def run(days: int | None = None, limit: int = BATCH) -> dict:
	"""Archive eligible bookings older than ``days`` (default: the setting). Returns counts and blockers."""
	days = cint(
		days if days is not None else frappe.db.get_single_value("Rental Settings", "archive_after_days")
	)
	out = {"archived": 0, "blocked": 0, "failed": 0, "blockers": {}}
	if days <= 0:
		return out
	for name in candidates(days, limit):
		frappe.db.savepoint("rental_archive")
		try:
			result = archive_booking(name)
		except Exception:
			frappe.db.rollback(save_point="rental_archive")
			frappe.log_error(title=f"Rental archive failed for {name}")
			out["failed"] += 1
			continue
		if result.startswith("blocked:"):
			out["blocked"] += 1
			kind = result.split(":", 1)[1]
			out["blockers"][kind] = out["blockers"].get(kind, 0) + 1
		else:
			out["archived"] += 1
	return out


def run_due() -> dict:
	"""Scheduler (daily)."""
	return run()


def preview(days: int) -> dict:
	"""What a run would do, without changing anything."""
	check_permission()
	ok, blocked = 0, {}
	for name in candidates(days, 1000):
		_with, blockers = dependents(name)
		if blockers:
			blocked[blockers[0]] = blocked.get(blockers[0], 0) + 1
		else:
			ok += 1
	return {"ready": ok, "blocked": sum(blocked.values()), "blockers": blocked}


def run_now(days: int | None = None) -> dict:
	check_permission()
	return run(days)


def listing(search: str | None = None, start: int = 0, page_length: int = 20) -> dict:
	check_permission()
	size = max(1, min(cint(page_length) or 20, 100))
	like = f"%{search}%" if search else None
	rows = frappe.get_all(
		ARCHIVE,
		or_filters=[["booking", "like", like], ["customer", "like", like]] if like else None,
		fields=[
			"booking",
			"customer",
			"status",
			"from_datetime",
			"to_datetime",
			"grand_total",
			"currency",
			"archived_on",
		],
		order_by="to_datetime desc",
		limit_start=max(0, cint(start)),
		limit=size + 1,
	)
	return {
		"rows": rows[:size],
		"more": len(rows) > size,
		"total": frappe.db.count(ARCHIVE),
		"days": cint(frappe.db.get_single_value("Rental Settings", "archive_after_days")),
	}


def get(name: str) -> dict:
	"""The archived booking with its records, as stored."""
	check_permission()
	import json

	row = frappe.get_doc(ARCHIVE, name)
	return json.loads(row.payload)


def _put_back(data: dict) -> None:
	doc = frappe.get_doc(data)
	doc.db_insert()
	keep_series(doc.name)
	for child in doc.get_all_children():
		child.db_insert()


def restore(name: str) -> dict:
	"""Put a booking and its records back in the live tables, then remove the archive row."""
	check_permission()
	if frappe.db.exists(BOOKING, name):
		frappe.throw(_("Booking {0} is already live").format(name))
	data = get(name)
	_put_back(data["booking"])
	for rows in data["records"].values():
		for row in rows:
			_put_back(row)
	# restore finished: the archive record has served its purpose (role checked by the API)
	frappe.delete_doc(ARCHIVE, name, force=True, ignore_permissions=True, delete_permanently=True)
	return {"name": name, "records": sum(len(v) for v in data["records"].values())}
