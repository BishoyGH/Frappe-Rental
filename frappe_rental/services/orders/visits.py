"""Service visits (R052): a visit, repair, cleaning round or guard shift is a native Task.

The Task carries the rental order, the unit and the kind (custom fields). The people's hours are native
Timesheets, linked to the Task and the order, so the same code serves a technician's visit, a cleaner's round and
a guard's shift. A recurring type (`Rental Type.visit_every_days`) gets its visits planned ahead, once each.
A reading taken at a visit goes to the machine's meter.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, get_datetime, getdate, now_datetime

from frappe_rental.services.operations import events

KINDS = ("Visit", "Repair", "Cleaning", "Shift", "Inspection")
ACTIVITY = "Rental Visit"
HORIZON_DAYS = 60


def create(
	order: str | None,
	kind: str = "Visit",
	on=None,
	unit: str | None = None,
	subject: str | None = None,
	assignee: str | None = None,
	end=None,
) -> str:
	if kind not in KINDS:
		frappe.throw(_("Unknown visit kind {0}").format(kind))
	company = None
	if order:
		company, rtype = frappe.db.get_value("Rental Order", order, ["company", "rental_type"])
		if not company:
			frappe.throw(_("Unknown order {0}").format(order))
	start = get_datetime(on or now_datetime())
	doc = frappe.get_doc(
		{
			"doctype": "Task",
			"subject": (subject or _(kind))[:140],
			"status": "Open",
			"company": company,
			"exp_start_date": getdate(start),
			"exp_end_date": getdate(end or start),
			"rental_order": order,
			"rental_unit": unit,
			"visit_kind": kind,
		}
	)
	doc.insert()
	if assignee:
		assign(doc.name, assignee)
	return doc.name


def assign(task: str, user: str) -> None:
	if not frappe.db.exists("User", user):
		frappe.throw(_("Unknown user {0}").format(user))
	from frappe.desk.form.assign_to import add

	add(
		{
			"doctype": "Task",
			"name": task,
			"assign_to": [user],
			"description": frappe.db.get_value("Task", task, "subject"),
		}
	)


def _ensure_activity() -> str:
	if not frappe.db.exists("Activity Type", ACTIVITY):
		frappe.get_doc({"doctype": "Activity Type", "activity_type": ACTIVITY}).insert(
			ignore_permissions=True
		)  # setup data
	return ACTIVITY


def employee_for(user: str | None = None) -> str | None:
	return frappe.db.get_value("Employee", {"user_id": user or frappe.session.user, "status": "Active"})


def log_time(
	task: str, hours: float, employee: str | None = None, from_time=None, note: str | None = None
) -> str:
	"""Record hours worked on a task as a native Timesheet."""
	if flt(hours) <= 0:
		frappe.throw(_("Hours must be more than zero"))
	values = frappe.db.get_value("Task", task, ["rental_order", "company", "subject"], as_dict=True)
	if not values:
		frappe.throw(_("Unknown task {0}").format(task))
	employee = employee or employee_for()
	if not employee:
		frappe.throw(_("No employee is linked to your user. Choose an employee"))
	ts = frappe.get_doc(
		{
			"doctype": "Timesheet",
			"employee": employee,
			"company": values.company,
			"rental_order": values.rental_order,
			"time_logs": [
				{
					"activity_type": _ensure_activity(),
					"from_time": get_datetime(from_time or now_datetime()),
					"hours": flt(hours),
					"task": task,
					"description": note or values.subject,
				}
			],
		}
	)
	ts.insert()
	return ts.name


def hours_for(order: str) -> float:
	rows = frappe.db.sql(
		"""select sum(d.hours) from `tabTimesheet Detail` d join `tabTimesheet` t on t.name = d.parent
		where t.rental_order = %s and t.docstatus < 2""",
		order,
	)
	return flt(rows[0][0]) if rows else 0.0


def bill_timesheets(order: str) -> list[str]:
	"""Queue the hours of every Timesheet on the order as Timesheet charges (guard posts). Hours are priced at the
	order's Hour rate (the line's rate when it is billed per hour, else the item's rate card). One charge per
	Timesheet, so a second run adds nothing."""
	from frappe_rental.services.billing import billable_events
	from frappe_rental.services.orders import quoting

	doc = frappe.get_doc("Rental Order", order)
	rate = 0.0
	for line in doc.lines:
		card = quoting.card_for(doc, line) or {}
		rate = flt(line.rate) if line.time_unit == "Hour" else 0.0
		rate = rate or next(
			(flt(r.get("rate")) for r in card.get("rates", []) if r.get("time_unit") == "Hour"), 0.0
		)
		if rate:
			break
	if not rate:
		frappe.throw(_("Order {0} has no hourly rate to bill hours at").format(order))
	made = []
	for name in frappe.get_all("Timesheet", {"rental_order": order, "docstatus": ["<", 2]}, pluck="name"):
		ts = frappe.get_doc("Timesheet", name)
		hours = sum(flt(d.hours) for d in ts.time_logs)
		if hours > 0:
			made.append(
				billable_events.add(
					order,
					"Timesheet",
					flt(hours * rate, 2),
					description=_("{0} hours worked ({1})").format(hours, name),
					source=ts,
				)
			)
	return made


def complete(task: str, reading: float | None = None, note: str | None = None) -> str:
	"""Close a visit. A meter reading taken on the visit goes to the machine's meter."""
	doc = frappe.get_doc("Task", task)
	doc.check_permission("write")
	if doc.status == "Completed":
		return doc.name
	if reading is not None:
		from frappe_rental.services.orders import meters

		if not doc.rental_unit:
			frappe.throw(_("This visit has no unit to read"))
		key = None
		if doc.rental_order:
			order = frappe.get_doc("Rental Order", doc.rental_order)
			key = next((r.row_key for r in order.lines if r.rental_unit == doc.rental_unit), None)
		meters.record(doc.rental_unit, reading, "Visit", doc.rental_order, key, task=doc.name)
	doc.status = "Completed"
	if note:
		doc.add_comment("Comment", note)
	doc.save()
	events.emit("visit_done", doc)
	return doc.name


def plan_order(order, horizon_days: int = HORIZON_DAYS) -> list[str]:
	"""Plan the recurring visits of an order that is running. One Task per date; running twice adds nothing."""
	rtype = frappe.get_cached_doc("Rental Type", order.rental_type)
	every = cint(rtype.visit_every_days)
	if not every or order.status not in ("Confirmed", "Active"):
		return []
	last = add_days(getdate(now_datetime()), horizon_days)
	if not order.open_ended and order.end_datetime:
		last = min(last, getdate(order.end_datetime))
	day = getdate(order.start_datetime)
	made = []
	while day <= last:
		if day >= getdate(now_datetime()) and not frappe.db.exists(
			"Task", {"rental_order": order.name, "visit_kind": "Visit", "exp_start_date": day}
		):
			made.append(create(order.name, "Visit", day, subject=_("Visit: {0}").format(order.name)))
		day = add_days(day, every)
	return made


def plan_due() -> list[str]:
	"""Daily: plan recurring visits for every running order of a recurring type."""
	types = frappe.get_all("Rental Type", filters={"visit_every_days": [">", 0]}, pluck="name")
	made = []
	for name in frappe.get_all(
		"Rental Order",
		filters={"status": ["in", ["Confirmed", "Active"]], "rental_type": ["in", types]},
		pluck="name",
	):
		made += plan_order(frappe.get_doc("Rental Order", name))
	return made
