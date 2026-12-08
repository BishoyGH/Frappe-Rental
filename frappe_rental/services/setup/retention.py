"""Data retention (F173): scheduled purge of ID images and numbers from check-ins.

Rental Settings ``id_retention_days`` above zero deletes the private ID file and clears the ID number of every
Rental Check In whose booking ended more than that many days ago. A purged record keeps its status and signature
audit fields, so the fact of the check-in stays. Running twice changes nothing.
"""

import frappe
from frappe.utils import add_days, cint, now_datetime

DOCTYPE = "Rental Check In"


def purge_check_in(name: str) -> bool:
	"""Delete one check-in's ID file and number. Returns False when there was nothing to remove."""
	doc = frappe.get_doc(DOCTYPE, name)
	files = frappe.get_all(
		"File", filters={"attached_to_doctype": DOCTYPE, "attached_to_name": name}, pluck="name"
	)
	if not (files or doc.id_document or doc.id_number):
		return False
	for f in files:
		frappe.delete_doc("File", f, ignore_permissions=True, force=True)  # retention policy, system job
	doc.db_set({"id_document": None, "id_number": None})
	return True


def purge_expired(today=None) -> int:
	"""Scheduler (daily). Returns how many check-ins were purged."""
	days = cint(frappe.db.get_single_value("Rental Settings", "id_retention_days"))
	if days <= 0:
		return 0
	limit = add_days(today or now_datetime(), -days)
	rows = frappe.db.sql(
		"""select c.name from `tabRental Check In` c join `tabRental Booking` b on b.name = c.rental_booking
		where b.to_datetime < %s and (ifnull(c.id_document, '') != '' or ifnull(c.id_number, '') != '')""",
		(limit,),
		pluck=True,
	)
	return sum(1 for name in rows if purge_check_in(name))
