"""WhatsApp notifications through a provider adapter (F109).

Staff map events to approved message templates in Rental Settings. When such an event fires for a customer who
agreed to WhatsApp messages (opt-in) and has a number, the template is sent with two variables: the customer's
name and the reference of the document. A missing opt-in or number sends nothing. Delivery runs on the queue
after commit; a failed send is logged and never breaks the business action. Events fire once, so a rerun does
not send twice. WhatsApp Cloud API ships here; other providers register in ``PROVIDERS``.
"""

import re

import frappe
import requests

TIMEOUT_SECONDS = 10
GRAPH = "https://graph.facebook.com/v20.0"


class CloudApiAdapter:
	name = "Cloud API"

	def _post(self, phone_number_id: str, token: str, body: dict) -> dict:
		"""One API call. Tests replace this method."""
		res = requests.post(
			f"{GRAPH}/{phone_number_id}/messages",
			json=body,
			headers={"Authorization": f"Bearer {token}"},
			timeout=TIMEOUT_SECONDS,
		)
		res.raise_for_status()
		return res.json()

	def send_template(self, phone_number_id, token, to: str, template: str, language: str, params: list):
		return self._post(
			phone_number_id,
			token,
			{
				"messaging_product": "whatsapp",
				"to": to,
				"type": "template",
				"template": {
					"name": template,
					"language": {"code": language},
					"components": [
						{"type": "body", "parameters": [{"type": "text", "text": str(p)} for p in params]}
					],
				},
			},
		)


PROVIDERS = {"Cloud API": CloudApiAdapter}


def parse_templates(text: str) -> dict[str, tuple[str, str]]:
	"""``event=template[:lang]`` lines to {event: (template, language)}."""
	out = {}
	for line in (text or "").splitlines():
		match = re.fullmatch(r"\s*(\w+)\s*=\s*([\w]+)(?::([\w-]+))?\s*", line)
		if match:
			out[match.group(1)] = (match.group(2), match.group(3) or "en")
	return out


def normalise_number(number: str | None) -> str | None:
	digits = re.sub(r"[^\d]", "", number or "")
	return digits if 8 <= len(digits) <= 15 else None


def recipient(customer: str | None) -> tuple[str | None, str | None]:
	"""(number, customer name) when the customer opted in and has a usable number."""
	if not customer:
		return None, None
	row = frappe.db.get_value(
		"Customer",
		customer,
		["rental_whatsapp_opt_in", "rental_whatsapp_number", "customer_name"],
		as_dict=True,
	)
	if not row or not row.rental_whatsapp_opt_in:
		return None, None
	return normalise_number(row.rental_whatsapp_number), row.customer_name


def preferences(customer: str | None) -> tuple[str | None, set[str]]:
	"""(preferred language, muted event names) from the customer record (F111)."""
	if not customer:
		return None, set()
	row = frappe.db.get_value(
		"Customer", customer, ["rental_notify_language", "rental_muted_events"], as_dict=True
	)
	if not row:
		return None, set()
	muted = {line.strip() for line in (row.rental_muted_events or "").splitlines() if line.strip()}
	return (row.rental_notify_language or "").strip() or None, muted


def deliver(to: str, template: str, language: str, params: list) -> bool:
	try:
		name = frappe.db.get_single_value("Rental Settings", "whatsapp_provider")
		cls = PROVIDERS.get(name or "")
		token = frappe.utils.password.get_decrypted_password(
			"Rental Settings", "Rental Settings", "whatsapp_token", raise_exception=False
		)
		phone_id = frappe.db.get_single_value("Rental Settings", "whatsapp_phone_number_id")
		if not (cls and token and phone_id):
			return False
		cls().send_template(phone_id, token, to, template, language, params)
		return True
	except Exception:
		frappe.log_error(title="Rental WhatsApp message failed")
		return False


def dispatch(log) -> bool:
	"""Send the mapped template for ``log``. True when handed on; False when skipped or parked (F121)."""
	if not frappe.db.get_single_value("Rental Settings", "whatsapp_provider"):
		return False
	templates = parse_templates(frappe.db.get_single_value("Rental Settings", "whatsapp_templates"))
	if log.event not in templates:
		return False
	number, name = recipient(log.customer)
	if not number:
		return False
	template, language = templates[log.event]
	preferred, muted = preferences(log.customer)
	if log.event in muted:
		return False
	language = preferred or language
	from frappe_rental.services import outbound

	if outbound.reason_to_wait(log.customer):
		outbound.park(log.name)
		return False
	outbound.record(log.customer)
	params = [name, log.reference_name]
	if frappe.flags.in_test:
		deliver(number, template, language, params)
	else:
		frappe.enqueue(
			deliver,
			to=number,
			template=template,
			language=language,
			params=params,
			enqueue_after_commit=True,
			queue="short",
		)
	return True


def send_payment_link(booking, purpose: str = "Balance") -> dict:
	"""Send the customer a hosted payment page for what the booking owes (F058, F065).

	Needs a template mapped to ``payment_link`` in Rental Settings (variables: name, booking, link), an opt-in
	and a number. The link is created either way, so staff can also copy it. ``sent`` says whether a message left.
	"""
	from frappe_rental.services import payments

	success, cancel = payments.urls(booking.name)
	started = payments.start(booking, purpose, success, cancel)
	out = {"payment": started["payment"], "payment_url": started["payment_url"], "sent": False}
	template = parse_templates(frappe.db.get_single_value("Rental Settings", "whatsapp_templates")).get(
		"payment_link"
	)
	number, name = recipient(booking.customer)
	if template and number and frappe.db.get_single_value("Rental Settings", "whatsapp_provider"):
		out["sent"] = deliver(number, template[0], template[1], [name, booking.name, started["payment_url"]])
	return out
