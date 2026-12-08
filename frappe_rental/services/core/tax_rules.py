"""Tax rules per location and per customer (F030).

A Rental Tax Rule says that bookings at a location, for a customer group or for one customer are either VAT
exempt (the booking gets no tax template) or use a different Sales Taxes and Charges Template, for example one
with a tourist tax row. An empty criterion matches anything. When several rules match, the highest ``priority``
wins, then the most specific one (customer over group over location). The chosen template then flows through
totals, invoices and consolidated billing like any other, so nothing downstream needs to know about rules.

``template_for`` returns ``(matched, template)``: ``matched`` is False when no rule applies, so the rental
type's own template is kept; an exemption is ``(True, None)``.
"""

import frappe
from frappe import _
from frappe.utils import cint

from frappe_rental.services.core import pricing

DOCTYPE = "Rental Tax Rule"
FIELDS = [
	"name",
	"rule_name",
	"enabled",
	"effect",
	"tax_template",
	"location",
	"customer_group",
	"customer",
	"priority",
]


def _rules() -> list[dict]:
	return frappe.get_all(DOCTYPE, filters={"enabled": 1}, fields=FIELDS)


def template_for(location: str | None, customer: str | None) -> tuple[bool, str | None]:
	group = customer and frappe.db.get_value("Customer", customer, "customer_group")
	best = None
	for rule in _rules():
		if rule.location and rule.location != location:
			continue
		if rule.customer and rule.customer != customer:
			continue
		if rule.customer_group and not pricing._in_group(group, rule.customer_group):
			continue
		key = (
			cint(rule.priority),
			4 * bool(rule.customer) + 2 * bool(rule.customer_group) + bool(rule.location),
		)
		if best is None or key > best[0]:
			best = (key, rule)
	if not best:
		return False, None
	rule = best[1]
	return True, (rule.tax_template if rule.effect == "Use template" else None)


def apply(doc, default_template: str | None) -> None:
	"""Set ``doc.taxes_and_charges`` from the matching rule, unless the user picked their own template."""
	if doc.taxes_and_charges and doc.taxes_and_charges != default_template and not doc.is_new():
		return
	matched, template = template_for(doc.location, doc.customer)
	if matched:
		doc.taxes_and_charges = template
	elif not doc.taxes_and_charges:
		doc.taxes_and_charges = default_template


def listing() -> list[dict]:
	return frappe.get_list(DOCTYPE, fields=FIELDS, order_by="priority desc, modified desc", limit=200)


def save(values: dict) -> str:
	effect = values.get("effect") or "Exempt"
	if effect not in ("Exempt", "Use template"):
		frappe.throw(_("Choose Exempt or Use template"))
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"rule_name": (values.get("rule_name") or "").strip(),
			"effect": effect,
			"tax_template": values.get("tax_template") or None,
			"location": values.get("location") or None,
			"customer_group": values.get("customer_group") or None,
			"customer": values.get("customer") or None,
			"priority": cint(values.get("priority")),
			"enabled": 1,
		}
	)
	if not doc.rule_name:
		frappe.throw(_("Give the rule a name"))
	doc.insert()
	return doc.name
