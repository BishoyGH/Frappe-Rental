"""Template editor for the bundled email Notifications (F114).

Lists the Notifications the app installs (names start with "Rental: "), lets a manager change the subject, the body
and whether it is on, shows a live preview rendered with a sample event, and sends a test email to the editor's own
address only. Jinja is rendered with Frappe's sandbox, so a template cannot reach beyond ``doc`` and the standard
Jinja helpers. Saving checks that the template renders before it is stored.
"""

import frappe
from frappe import _
from frappe.utils import escape_html

PREFIX = "Rental: "
EDITORS = ("Rental Admin", "Rental Manager", "System Manager")
MAX_LEN = 10000


def _require_editor() -> None:
	if not set(frappe.get_roles()) & set(EDITORS):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _get(name: str):
	if not isinstance(name, str) or not name.startswith(PREFIX) or not frappe.db.exists("Notification", name):
		frappe.throw(_("Unknown template"), frappe.DoesNotExistError)
	return frappe.get_doc("Notification", name)


def listing() -> list[dict]:
	_require_editor()
	return frappe.get_all(
		"Notification",
		filters={"name": ["like", PREFIX + "%"], "channel": "Email"},
		fields=["name", "subject", "enabled", "condition", "modified"],
		order_by="name asc",
	)


def detail(name: str) -> dict:
	_require_editor()
	n = _get(name)
	return {
		"name": n.name,
		"subject": n.subject,
		"message": n.message,
		"enabled": n.enabled,
		"condition": n.condition,
	}


def sample_context(name: str) -> dict:
	"""A recent event matching the template's condition if there is one, else an invented one."""
	n = _get(name)
	event = ""
	if n.condition and "'" in n.condition:
		event = n.condition.split("'")[1]
	row = None
	if event:
		row = frappe.db.get_value(
			"Rental Event Log",
			{"event": event},
			["event", "reference_doctype", "reference_name", "customer", "email"],
			as_dict=True,
			order_by="creation desc",
		)
	doc = frappe._dict(
		row
		or {
			"event": event,
			"reference_doctype": "Rental Booking",
			"reference_name": "RB-0001",
			"customer": _("Sample customer"),
			"email": frappe.session.user,
		}
	)
	return {"doc": doc, "sample": not row}


def render(subject: str, message: str, name: str) -> dict:
	"""Render ``subject`` and ``message`` for a sample event. Template errors are reported, not raised."""
	_require_editor()
	for label, text in ((_("Subject"), subject), (_("Message"), message)):
		if not isinstance(text, str) or len(text) > MAX_LEN:
			frappe.throw(_("{0} is missing or too long").format(label))
	ctx = sample_context(name)
	try:
		return {
			"subject": frappe.render_template(subject, {"doc": ctx["doc"]}),
			"message": frappe.render_template(message, {"doc": ctx["doc"]}),
			"sample": ctx["sample"],
			"error": None,
		}
	except Exception as e:
		return {
			"subject": "",
			"message": "",
			"sample": ctx["sample"],
			"error": escape_html(str(e)) or type(e).__name__,
		}


def save(name: str, subject: str, message: str, enabled=None) -> dict:
	_require_editor()
	n = _get(name)
	result = render(subject, message, name)
	if result["error"]:
		frappe.throw(_("The template does not render: {0}").format(result["error"]))
	n.subject = subject
	n.message = message
	if enabled is not None:
		n.enabled = 1 if int(enabled) else 0
	# Notification write needs System Manager; this screen is for rental managers and only touches the app's own templates
	n.save(ignore_permissions=True)
	return detail(name)


def test_send(name: str, subject: str, message: str) -> dict:
	"""Email the rendered template to the signed-in editor, never to anyone else."""
	_require_editor()
	result = render(subject, message, name)
	if result["error"]:
		frappe.throw(_("The template does not render: {0}").format(result["error"]))
	address = frappe.db.get_value("User", frappe.session.user, "email")
	if not address:
		frappe.throw(_("Your user has no email address"))
	frappe.sendmail(
		recipients=[address],
		subject=_("[Test] {0}").format(result["subject"]),
		message=result["message"],
		now=False,
	)
	return {"sent_to": address}
