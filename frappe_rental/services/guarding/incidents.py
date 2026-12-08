"""Guard incidents and equipment (F282, F283)."""

import frappe
from frappe import _
from frappe.utils import (
	cint,
	get_datetime,
	getdate,
	now_datetime,
	nowdate,
)

from frappe_rental.services.operations import events


# ---------------------------------------------------------------- incidents (F282)
def validate_incident(doc) -> None:
	post = frappe.db.get_value("Rental Post", doc.post, ["customer"], as_dict=True)
	doc.customer = post.customer if post else None
	if doc.shift and frappe.db.get_value("Rental Shift", doc.shift, "post") != doc.post:
		frappe.throw(_("The shift belongs to another post"))
	if doc.client_notified and not doc.notified_on:
		doc.notified_on = now_datetime()


def report_incident(
	post: str,
	description: str,
	severity: str = "Low",
	occurred_at=None,
	guard: str | None = None,
	shift: str | None = None,
	photo: str | None = None,
) -> str:
	doc = frappe.get_doc(
		{
			"doctype": "Rental Incident",
			"post": post,
			"description": description,
			"severity": severity,
			"occurred_at": get_datetime(occurred_at) if occurred_at else now_datetime(),
			"guard": guard,
			"shift": shift,
			"photo": photo,
		}
	)
	doc.insert()
	events.emit("incident_reported", doc)
	return doc.name


def share_with_client(incident: str) -> dict:
	doc = frappe.get_doc("Rental Incident", incident)
	if not doc.customer:
		frappe.throw(_("The post has no customer to share this with"))
	first = not doc.client_notified
	if first:
		doc.client_notified = 1
		doc.save()
	emailed = _email_client(doc) if first else False  # sharing twice does not send twice
	return {"client_notified": 1, "notified_on": doc.notified_on, "emailed": emailed}


def _email_client(doc) -> bool:
	"""Tell the client by email that an incident at their post was shared with them (F326)."""
	from frappe_rental.services.core import customer_language
	from frappe_rental.services.setup import rtl

	email = frappe.db.get_value("Customer", doc.customer, "email_id")
	if not email:
		return False
	post = frappe.db.get_value("Rental Post", doc.post, "post_name") or doc.post
	try:
		with customer_language.using(doc.customer) as lang:
			rtl.mail(
				[email],
				_("Incident at {0}").format(post),
				"<p>"
				+ frappe.utils.escape_html(
					_("An incident at {0} on {1} was shared with you.").format(post, doc.occurred_at)
				)
				+ "</p><p>"
				+ frappe.utils.escape_html(doc.description or "")
				+ "</p>",
				lang,
				now=False,
			)
		return True
	except frappe.OutgoingEmailError:  # no outgoing account yet: the incident is still shared in the portal
		return False


def close_incident(incident: str) -> None:
	doc = frappe.get_doc("Rental Incident", incident)
	if doc.status != "Closed":
		doc.status = "Closed"
		doc.save()


INCIDENT_FIELDS = [
	"name",
	"post",
	"guard",
	"shift",
	"occurred_at",
	"severity",
	"status",
	"description",
	"photo",
	"client_notified",
	"notified_on",
]


def incidents(status: str | None = None, post: str | None = None) -> list[dict]:
	filters = {}
	if status:
		filters["status"] = status
	if post:
		filters["post"] = post
	return frappe.get_all(
		"Rental Incident", filters=filters, fields=INCIDENT_FIELDS, order_by="occurred_at desc", limit=200
	)


def client_incidents(customer: str, contract: str | None = None) -> list[dict]:
	"""What a customer may see: incidents at their posts that staff shared with them."""
	filters = {"customer": customer, "client_notified": 1}
	rows = frappe.get_all(
		"Rental Incident",
		filters=filters,
		fields=["post", "occurred_at", "severity", "status", "description", "photo"],
		order_by="occurred_at desc",
		limit=100,
	)
	if contract:
		posts = set(frappe.get_all("Rental Post", filters={"contract": contract}, pluck="name"))
		rows = [r for r in rows if r.post in posts]
	for r in rows:
		r["post_name"] = frappe.db.get_value("Rental Post", r.post, "post_name")
	return rows


# ---------------------------------------------------------------- equipment (F283)
def validate_guard_equipment(doc) -> None:
	if doc.returned_on and getdate(doc.returned_on) < getdate(doc.issued_on):
		frappe.throw(_("It cannot come back before it was issued"))
	if doc.returned_on and not doc.condition_back:
		doc.condition_back = "Good"
	if cint(doc.quantity) < 1:
		frappe.throw(_("Quantity must be at least 1"))


def issue_equipment(
	guard: str, item: str, quantity: int = 1, serial_no: str | None = None, issued_on=None
) -> str:
	if frappe.db.get_value("Rental Guard", guard, "status") != "Active":
		frappe.throw(_("Only an active guard can be issued equipment"))
	if serial_no and frappe.db.exists(
		"Rental Guard Equipment",
		{"item_name": item, "serial_no": serial_no, "returned_on": ["is", "not set"]},
	):
		frappe.throw(_("{0} {1} is already issued").format(item, serial_no))
	doc = frappe.get_doc(
		{
			"doctype": "Rental Guard Equipment",
			"guard": guard,
			"item_name": item,
			"quantity": quantity,
			"serial_no": serial_no,
			"issued_on": getdate(issued_on or nowdate()),
		}
	)
	doc.insert()
	return doc.name


def return_equipment(name: str, condition: str = "Good", returned_on=None) -> str:
	doc = frappe.get_doc("Rental Guard Equipment", name)
	if doc.returned_on:
		return doc.name  # safe to repeat
	doc.returned_on = getdate(returned_on or nowdate())
	doc.condition_back = condition
	doc.save()
	return doc.name


def outstanding_equipment(guard: str) -> list[dict]:
	return frappe.get_all(
		"Rental Guard Equipment",
		filters={"guard": guard, "returned_on": ["is", "not set"]},
		fields=["name", "item_name", "quantity", "serial_no", "issued_on"],
		order_by="issued_on",
	)
