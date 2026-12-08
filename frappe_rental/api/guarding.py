"""Security guarding API (F275 to F283): guards, posts, roster, attendance, incidents, equipment.

Checks permissions and input, then calls ``services/guarding/guarding.py``.
"""

import frappe
from frappe import _

from frappe_rental.permissions import require_signed_in
from frappe_rental.services.contracts import contract_views
from frappe_rental.services.guarding import guard_billing, guarding
from frappe_rental.services.setup.idempotency import idempotent

GUARD_FIELDS = [
	"name",
	"guard_name",
	"role_title",
	"status",
	"phone",
	"licence_no",
	"licence_expiry",
	"training_cert_no",
	"training_expiry",
	"medical_expiry",
	"employee",
	"rate",
]
POST_FIELDS = [
	"name",
	"post_name",
	"customer",
	"contract",
	"site_label",
	"status",
	"shift_hours",
	"day_headcount",
	"night_headcount",
	"address",
	"equipment",
	"instructions",
	"billing_basis",
	"rate",
	"night_rate",
	"night_premium_percent",
	"holiday_premium_percent",
	"holiday_list",
	"overtime_premium_percent",
	"shortfall_credit_percent",
]
GUARD_EDIT = {f for f in GUARD_FIELDS if f != "name"} | {"notes"}
POST_EDIT = {f for f in POST_FIELDS if f != "name"}


def _can(doctype: str, ptype: str = "read", name: str | None = None) -> None:
	if not frappe.has_permission(doctype, ptype, name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _pick(values: dict | str | None, allowed: set) -> dict:
	values = frappe.parse_json(values) if isinstance(values, str) else (values or {})
	return {k: v for k, v in values.items() if k in allowed}


# ---- guards
@frappe.whitelist(methods=["GET", "POST"])
def guards(status: str | None = None) -> list[dict]:
	_can("Rental Guard")
	rows = frappe.get_all(
		"Rental Guard",
		filters={"status": status} if status else {},
		fields=GUARD_FIELDS,
		order_by="guard_name",
		limit=500,
	)
	today = frappe.utils.nowdate()
	for r in rows:
		r["problems"] = guarding.problems(r["name"], today) if r["status"] == "Active" else []
		r["equipment"] = guarding.outstanding_equipment(r["name"])
	return rows


@frappe.whitelist(methods=["POST"])
@idempotent
def save_guard(values: dict | str, name: str | None = None) -> str:
	data = _pick(values, GUARD_EDIT)
	if name:
		_can("Rental Guard", "write", name)
		doc = frappe.get_doc("Rental Guard", name)
		doc.update(data)
		doc.save()
	else:
		_can("Rental Guard", "create")
		doc = frappe.get_doc({"doctype": "Rental Guard", **data})
		doc.insert()
	return doc.name


@frappe.whitelist(methods=["GET", "POST"])
def expiring(days: int = guarding.EXPIRY_WARNING_DAYS) -> list[dict]:
	_can("Rental Guard")
	return guarding.expiring(days)


# ---- posts
@frappe.whitelist(methods=["GET", "POST"])
def posts(status: str | None = None) -> list[dict]:
	_can("Rental Post")
	return frappe.get_all(
		"Rental Post",
		filters={"status": status} if status else {},
		fields=POST_FIELDS,
		order_by="post_name",
		limit=500,
	)


@frappe.whitelist(methods=["POST"])
@idempotent
def save_post(values: dict | str, name: str | None = None) -> str:
	data = _pick(values, POST_EDIT)
	if name:
		_can("Rental Post", "write", name)
		doc = frappe.get_doc("Rental Post", name)
		doc.update(data)
		doc.save()
	else:
		_can("Rental Post", "create")
		doc = frappe.get_doc({"doctype": "Rental Post", **data})
		doc.insert()
	return doc.name


# ---- roster and attendance
@frappe.whitelist(methods=["GET", "POST"])
def board(day: str | None = None) -> dict:
	_can("Rental Shift")
	day = day or frappe.utils.nowdate()
	return {"day": day, "posts": guarding.board(day), "overtime": guarding.overtime(day)}


@frappe.whitelist(methods=["POST"])
def generate_roster(
	post: str, start: str, days: int = 7, guards: list | str | None = None, rotate: int = 1
) -> dict:
	_can("Rental Shift", "create")
	_can("Rental Post", "read", post)
	pool = frappe.parse_json(guards) if isinstance(guards, str) else guards
	return guarding.generate(post, start, days, pool or None, bool(int(rotate)))


@frappe.whitelist(methods=["POST"])
def add_shift(post: str, day: str, shift_type: str, guard: str | None = None) -> str:
	_can("Rental Shift", "create")
	return guarding.add_shift(post, day, shift_type, guard or None)


@frappe.whitelist(methods=["POST"])
def replace_guard(shift: str, new_guard: str, note: str | None = None) -> str:
	_can("Rental Shift", "write", shift)
	return guarding.replace(shift, new_guard, note)


@frappe.whitelist(methods=["POST"])
def cancel_shift(shift: str) -> dict:
	_can("Rental Shift", "write", shift)
	guarding.cancel_shift(shift)
	return {"status": "Cancelled"}


@frappe.whitelist(methods=["POST"])
def check_in(shift: str, at: str | None = None, at_ms: int | None = None) -> dict:
	_can("Rental Shift", "write", shift)
	return guarding.check_in(shift, guarding.from_epoch_ms(at_ms) if at_ms else at)


@frappe.whitelist(methods=["POST"])
def check_out(shift: str, at: str | None = None, log: str | None = None, at_ms: int | None = None) -> dict:
	_can("Rental Shift", "write", shift)
	return guarding.check_out(shift, guarding.from_epoch_ms(at_ms) if at_ms else at, log)


# ---- incidents
@frappe.whitelist(methods=["GET", "POST"])
def incidents(status: str | None = None, post: str | None = None) -> list[dict]:
	_can("Rental Incident")
	return guarding.incidents(status, post)


@frappe.whitelist(methods=["POST"])
@idempotent
def report_incident(
	post: str,
	description: str,
	severity: str = "Low",
	guard: str | None = None,
	shift: str | None = None,
	photo: str | None = None,
	occurred_at: str | None = None,
) -> str:
	_can("Rental Incident", "create")
	if severity not in ("Low", "Medium", "High", "Critical"):
		frappe.throw(_("Unknown severity"))
	if not (description or "").strip():
		frappe.throw(_("Say what happened"))
	return guarding.report_incident(post, description.strip(), severity, occurred_at, guard, shift, photo)


@frappe.whitelist(methods=["POST"])
def share_incident(incident: str) -> dict:
	_can("Rental Incident", "write", incident)
	return guarding.share_with_client(incident)


@frappe.whitelist(methods=["POST"])
def close_incident(incident: str) -> dict:
	_can("Rental Incident", "write", incident)
	guarding.close_incident(incident)
	return {"status": "Closed"}


@frappe.whitelist(methods=["GET", "POST"])
def my_incidents(contract: str) -> list[dict]:
	"""Portal: incidents at the customer's posts that staff shared with them."""
	require_signed_in()
	doc = contract_views.customer_contract(contract)
	return guarding.client_incidents(doc.customer, doc.name)


# ---- equipment
@frappe.whitelist(methods=["POST"])
def issue_equipment(guard: str, item: str, quantity: int = 1, serial_no: str | None = None) -> str:
	_can("Rental Guard Equipment", "create")
	return guarding.issue_equipment(guard, item, int(quantity), serial_no or None)


@frappe.whitelist(methods=["POST"])
def return_equipment(name: str, condition: str = "Good") -> str:
	_can("Rental Guard Equipment", "write", name)
	if condition not in ("Good", "Worn", "Damaged", "Lost"):
		frappe.throw(_("Unknown condition"))
	return guarding.return_equipment(name, condition)


# ---- billing and shortfall credit (F280, F281)
@frappe.whitelist(methods=["GET", "POST"])
def billing_preview(post: str, start: str, end: str) -> dict:
	"""What a period would cost, without billing it."""
	_can("Rental Post", "read", post)
	_can("Rental Post Billing")
	return guard_billing.compute(post, start, end)


@frappe.whitelist(methods=["POST"])
@idempotent
def bill_period(post: str, start: str, end: str) -> dict:
	"""Bill a finished period of a post (safe to repeat)."""
	_can("Rental Post", "write", post)
	_can("Rental Post Billing", "create")
	return guard_billing.bill(post, start, end)


@frappe.whitelist(methods=["GET", "POST"])
def billing_history(post: str) -> list[dict]:
	_can("Rental Post", "read", post)
	_can("Rental Post Billing")
	return guard_billing.periods(post)
