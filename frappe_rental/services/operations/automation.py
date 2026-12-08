"""Rule engine (F241): "when this event happens, if the document matches, then do this".

Rules are Rental Automation Rule records. ``run`` is called by ``events.emit`` once per event, so a rule fires
once per event. Actions: notify the users of a role, tag the document, post a message to the chat webhook.
A rule that fails is logged and never breaks the action that raised the event.
"""

import frappe
from frappe import _
from frappe.utils import flt

from frappe_rental.services.core import staff_alerts
from frappe_rental.services.operations import chat_webhooks, events

ACTIONS = ("Notify role", "Add tag", "Post to chat")
OPS = ("=", "!=", ">", ">=", "<", "<=", "contains")


def validate_definition(doc) -> None:
	if doc.event not in events.EVENTS:
		frappe.throw(_("Unknown event {0}").format(doc.event))
	if doc.action not in ACTIONS:
		frappe.throw(_("Unknown action {0}").format(doc.action))
	if not (doc.action_value or "").strip():
		frappe.throw(_("Say which role, tag or message the action uses"))
	if doc.action == "Notify role" and not frappe.db.exists("Role", doc.action_value):
		frappe.throw(_("Unknown role {0}").format(doc.action_value))
	if (doc.condition_field or "").strip():
		if doc.condition_op not in OPS:
			frappe.throw(_("Unknown operator {0}").format(doc.condition_op))
	elif doc.condition_value:
		frappe.throw(_("A condition value needs a field"))


def matches(rule, doc) -> bool:
	field = (rule.condition_field or "").strip()
	if not field:
		return True
	if not doc.meta.has_field(field) and field != "name":
		return False
	actual, wanted = doc.get(field), rule.condition_value
	op = rule.condition_op or "="
	if op == "contains":
		return (wanted or "").lower() in str(actual or "").lower()
	if op in ("=", "!="):
		same = str(actual if actual is not None else "") == str(wanted or "")
		return same if op == "=" else not same
	try:
		a, w = flt(actual), flt(wanted)
	except Exception:
		return False
	return {">": a > w, ">=": a >= w, "<": a < w, "<=": a <= w}[op]


def run(log) -> int:
	"""Apply every enabled rule for ``log.event``. Returns the number of rules that fired."""
	rules = frappe.get_all(
		"Rental Automation Rule",
		filters={"enabled": 1, "event": log.event},
		fields=["name", "condition_field", "condition_op", "condition_value", "action", "action_value"],
	)
	if not rules or not frappe.db.exists(log.reference_doctype, log.reference_name):
		return 0
	doc = frappe.get_doc(log.reference_doctype, log.reference_name)
	fired = 0
	for rule in rules:
		frappe.db.savepoint("rental_rule")
		try:
			if matches(rule, doc):
				_apply(rule, doc, log)
				frappe.db.sql(
					"update `tabRental Automation Rule` set runs = coalesce(runs, 0) + 1 where name = %s",
					rule.name,
				)
				fired += 1
		except Exception:
			frappe.db.rollback(save_point="rental_rule")
			frappe.log_error(title=f"Rental automation rule {rule.name} failed")
	return fired


def _apply(rule, doc, log) -> None:
	value = rule.action_value.strip()
	if rule.action == "Notify role":
		text = f"{rule.name}: {doc.doctype} {doc.name}"
		for user in staff_alerts.users_with_role(value):
			alert = frappe.get_doc(
				{
					"doctype": "Notification Log",
					"for_user": user,
					"type": "Alert",
					"subject": text,
					"document_type": doc.doctype,
					"document_name": doc.name,
				}
			)
			alert.flags.ignore_permissions = True  # a system alert to the users of a role the rule names
			alert.insert()
	elif rule.action == "Add tag":
		from frappe.desk.doctype.tag.tag import add_tag

		add_tag(value, doc.doctype, doc.name)
	elif rule.action == "Post to chat":
		url, _events = chat_webhooks.configured()
		if url:
			text = f"{value}\n{frappe.utils.get_url_to_form(doc.doctype, doc.name)}"
			if frappe.flags.in_test:
				chat_webhooks.deliver(url, text)
			else:
				frappe.enqueue(
					chat_webhooks.deliver, url=url, text=text, enqueue_after_commit=True, queue="short"
				)
