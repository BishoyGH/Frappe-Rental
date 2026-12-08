"""Bulk contract generation from a terms template (F238).

``generate`` creates one Draft Rental Contract per customer with the same template, dates and term values.
It is safe to run twice: a customer who already has a non-ended contract from the same template starting on
the same date is skipped. Problems with one customer (a missing customer, a bad value) are reported and do
not stop the rest. Each contract is created in its own savepoint.
"""

import frappe
from frappe import _
from frappe.utils import getdate

from frappe_rental.services.contracts import contracts

MAX_CUSTOMERS = 200


def generate(
	terms_template: str,
	customers: list[str],
	start_date,
	end_date=None,
	values: dict | None = None,
	send: bool = False,
	company: str | None = None,
) -> dict:
	if not frappe.has_permission("Rental Contract", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if not frappe.db.exists("Rental Terms Template", terms_template):
		frappe.throw(_("Terms template not found"))
	customers = list(dict.fromkeys(c for c in customers or [] if c))
	if not customers:
		frappe.throw(_("Choose at least one customer"))
	if len(customers) > MAX_CUSTOMERS:
		frappe.throw(_("At most {0} contracts at a time").format(MAX_CUSTOMERS))
	values = values or {}
	bad = [k for k in values if k not in contracts.FROZEN]
	if bad:
		frappe.throw(_("These fields are not contract terms: {0}").format(", ".join(bad)))
	template = frappe.get_doc("Rental Terms Template", terms_template)
	company = (
		company
		or frappe.db.get_single_value("Rental Settings", "default_company")
		or frappe.db.get_single_value("Global Defaults", "default_company")
	)
	if not company:
		frappe.throw(_("Set a default company in Rental Settings"))
	out = {"created": [], "skipped": [], "errors": []}
	for customer in customers:
		existing = frappe.db.get_value(
			"Rental Contract",
			{
				"customer": customer,
				"terms_template": terms_template,
				"start_date": getdate(start_date),
				"status": ["not in", ("Ended", "Terminated")],
			},
		)
		if existing:
			out["skipped"].append({"customer": customer, "contract": existing})
			continue
		point = f"bulk_{frappe.generate_hash(length=8)}"
		frappe.db.savepoint(point)
		try:
			doc = frappe.get_doc(
				{
					"doctype": "Rental Contract",
					"customer": customer,
					"company": company,
					"language": template.language,
					"rental_type": template.rental_type,
					"terms_template": terms_template,
					"start_date": start_date,
					"end_date": end_date,
					"open_ended": 0 if end_date else 1,
					**values,
				}
			).insert()
			if send:
				contracts.send_for_signature(doc)
			out["created"].append({"customer": customer, "contract": doc.name})
		except Exception as e:
			frappe.db.rollback(save_point=point)
			out["errors"].append({"customer": customer, "error": str(e)})
	return out
