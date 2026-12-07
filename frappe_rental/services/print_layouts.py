"""Print layouts for the booking confirmation, handover form and contract (F102).

Three Jinja Print Formats ship with the app and are installed on migrate (existing ones are left alone, so a
customised copy survives). A Rental Type can name its own Print Format for each document; ``resolve`` returns that,
else the bundled default. ``render`` produces the HTML the staff app previews, and the PDF link uses Frappe's own
download endpoint, so printing, email attachments and the desk Print view all use the same layout.
"""

import frappe
from frappe import _

KINDS = {
	"Rental Booking": ("booking_print_format", "Rental Booking Confirmation"),
	"Rental Handover": ("handover_print_format", "Rental Handover Form"),
	"Rental Contract": ("contract_print_format", "Rental Contract Form"),
}

_STYLE = (
	"<style>.rl h2{margin:0 0 4px}.rl table{width:100%;border-collapse:collapse;margin:8px 0}"
	".rl th,.rl td{border-bottom:1px solid #ddd;padding:4px 6px;text-align:start}.rl .muted{color:#666}</style>"
)

BOOKING_HTML = (
	_STYLE
	+ """<div class="rl"><h2>{{ _("Booking confirmation") }}</h2><p class="muted">{{ show(doc.name) }}</p>
<p><b>{{ _("Customer") }}:</b> {{ doc.customer }}<br><b>{{ _("From") }}:</b> {{ show(frappe.format(doc.from_datetime, {"fieldtype": "Datetime"})) }}
<br><b>{{ _("To") }}:</b> {{ show(frappe.format(doc.to_datetime, {"fieldtype": "Datetime"})) }}</p>
<table><tr><th>{{ _("Item") }}</th><th>{{ _("Qty") }}</th><th>{{ _("Amount") }}</th></tr>
{% for l in doc.lines %}<tr><td>{{ l.rental_item }}</td><td>{{ show(l.qty) }}</td><td>{{ show(l.get_formatted("amount")) }}</td></tr>{% endfor %}</table>
<p><b>{{ _("Total") }}:</b> {{ show(doc.get_formatted("grand_total")) }}
{% if doc.deposit_required %}<br><b>{{ _("Deposit") }}:</b> {{ show(doc.get_formatted("deposit_required")) }}{% endif %}</p></div>"""
)

HANDOVER_HTML = (
	_STYLE
	+ """<div class="rl"><h2>{{ _("Handover form") }}</h2><p class="muted">{{ show(doc.name) }} - {{ doc.handover_type }}</p>
<p><b>{{ _("Booking") }}:</b> {{ doc.rental_booking }}<br><b>{{ _("Customer") }}:</b> {{ doc.customer }}</p>
<table><tr><th>{{ _("Unit") }}</th><th>{{ _("Qty") }}</th></tr>
{% for l in doc.lines %}<tr><td>{{ l.rental_unit or l.rental_item }}</td><td>{{ l.get("qty") or "" }}</td></tr>{% endfor %}</table>
<p><b>{{ _("Signed by") }}:</b> {{ doc.signed_by or "" }}</p></div>"""
)

CONTRACT_HTML = (
	_STYLE
	+ """<div class="rl"><h2>{{ _("Rental contract") }}</h2><p class="muted">{{ show(doc.name) }}</p>
<p><b>{{ _("Customer") }}:</b> {{ doc.customer }}<br><b>{{ _("Start") }}:</b> {{ show(doc.start_date) }}
<br><b>{{ _("End") }}:</b> {{ show(doc.end_date) if doc.end_date else _("Open-ended") }}</p>
<div>{{ doc.rendered_terms or "" }}</div>
<p><b>{{ _("Signed by") }}:</b> {{ doc.signed_by or "" }} {{ show(doc.signed_on or "") }}</p></div>"""
)

INVOICE_HTML = (
	_STYLE
	+ """<div class="rl"><h2>{{ _("Invoice") }}</h2><p class="muted">{{ show(doc.name) }} - {{ show(doc.posting_date) }}</p>
<p><b>{{ _("Customer") }}:</b> {{ doc.customer_name or doc.customer }}<br><b>{{ _("Due") }}:</b> {{ show(doc.due_date) }}</p>
<table><tr><th>{{ _("Item") }}</th><th>{{ _("Qty") }}</th><th>{{ _("Amount") }}</th></tr>
{% for l in doc.items %}<tr><td>{{ l.item_name or l.item_code }}</td><td>{{ show(l.qty) }}</td><td>{{ show(l.get_formatted("amount")) }}</td></tr>{% endfor %}</table>
<p><b>{{ _("Total") }}:</b> {{ show(doc.get_formatted("grand_total")) }}
<br><b>{{ _("Outstanding") }}:</b> {{ show(doc.get_formatted("outstanding_amount")) }}</p></div>"""
)

RECEIPT_HTML = (
	_STYLE
	+ """<div class="rl"><h2>{{ _("Receipt") }}</h2><p class="muted">{{ show(doc.name) }} - {{ show(doc.posting_date) }}</p>
<p><b>{{ _("Received from") }}:</b> {{ doc.party_name or doc.party }}<br><b>{{ _("Mode of payment") }}:</b> {{ doc.mode_of_payment or "" }}
<br><b>{{ _("Amount") }}:</b> {{ show(doc.get_formatted("paid_amount")) }}</p>
{% if doc.references %}<table><tr><th>{{ _("Document") }}</th><th>{{ _("Allocated") }}</th></tr>
{% for r in doc.references %}<tr><td>{{ r.reference_name }}</td><td>{{ show(r.get_formatted("allocated_amount")) }}</td></tr>{% endfor %}</table>{% endif %}</div>"""
)

DEFAULTS = {
	"Rental Invoice": ("Sales Invoice", INVOICE_HTML),
	"Rental Receipt": ("Payment Entry", RECEIPT_HTML),
	"Rental Booking Confirmation": ("Rental Booking", BOOKING_HTML),
	"Rental Handover Form": ("Rental Handover", HANDOVER_HTML),
	"Rental Contract Form": ("Rental Contract", CONTRACT_HTML),
}


def install() -> list[str]:
	"""Create the bundled Print Formats that do not exist yet. Safe to run on every migrate."""
	created = []
	for name, (doctype, html) in DEFAULTS.items():
		if frappe.db.exists("Print Format", name):
			continue
		frappe.get_doc(
			{
				"doctype": "Print Format",
				"name": name,
				"doc_type": doctype,
				"module": "Rental",
				"standard": "No",
				"custom_format": 1,
				"print_format_type": "Jinja",
				"html": html,
			}
		).insert(ignore_permissions=True)  # bundled layouts installed by setup
		created.append(name)
	return created


def _rental_type(doc) -> str | None:
	if doc.doctype == "Rental Handover" and doc.get("rental_booking"):
		return frappe.db.get_value("Rental Booking", doc.rental_booking, "rental_type")
	return doc.get("rental_type")


def resolve(doc) -> str:
	"""The Print Format for ``doc``: the Rental Type's own choice, else the bundled default."""
	if doc.doctype not in KINDS:
		frappe.throw(_("{0} has no rental print layout").format(_(doc.doctype)))
	field, default = KINDS[doc.doctype]
	rental_type = _rental_type(doc)
	chosen = frappe.db.get_value("Rental Type", rental_type, field) if rental_type else None
	if chosen and frappe.db.exists("Print Format", chosen):
		return chosen
	return default


def render(doctype: str, name: str, print_format: str | None = None) -> dict:
	doc = frappe.get_doc(doctype, name)
	if not frappe.has_permission(doctype, "print", doc) and not frappe.has_permission(doctype, "read", doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	chosen = print_format or resolve(doc)
	layout = frappe.get_cached_doc("Print Format", chosen)
	if layout.print_format_type != "Jinja" or not layout.html:
		frappe.throw(_("{0} is not an HTML print format").format(chosen))
	# the layout's own HTML, without Frappe's page chrome: the staff app frames it, the PDF link prints the full page
	html = frappe.render_template(layout.html, {"doc": doc})
	return {"print_format": chosen, "html": html, "pdf_url": pdf_url(doctype, name, chosen)}


def pdf_url(doctype: str, name: str, print_format: str) -> str:
	from urllib.parse import urlencode

	query = urlencode({"doctype": doctype, "name": name, "format": print_format})
	return f"/api/method/frappe.utils.print_format.download_pdf?{query}"
