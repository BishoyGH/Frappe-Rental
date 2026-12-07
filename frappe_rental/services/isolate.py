"""Run one item of a scheduler loop so a failure there does not stop or roll back the others."""

import frappe

POINT = "rental_isolated_item"


def call(label: str, fn, *args, **kwargs):
	"""Return ``(True, result)``, or ``(False, None)`` after rolling back and logging the error."""
	frappe.db.savepoint(POINT)
	try:
		return True, fn(*args, **kwargs)
	except Exception:
		frappe.db.rollback(save_point=POINT)
		frappe.log_error(title=f"Rental scheduler: {label} failed")
		return False, None
