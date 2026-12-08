"""Background job dashboard (F182): failed and queued jobs, scheduled job failures, retry.

Failed jobs come from the RQ Job list (a virtual DocType of Frappe) and Scheduled Job Log. `retry` re-runs a
failed *scheduled* job of this app only; it never runs a method the caller names.
"""

import frappe
from frappe import _

APP_PREFIX = "frappe_rental."


def _rq_jobs(status: str, limit: int = 50) -> list[dict]:
	try:
		rows = frappe.get_all(
			"RQ Job",
			filters={"status": status},
			fields=["name", "job_name", "queue", "status", "creation", "exc_info"],
			limit=limit,
		)
	except Exception:  # virtual list unavailable without a worker or redis
		return []
	return [
		{
			"name": r.get("name"),
			"job": r.get("job_name"),
			"queue": r.get("queue"),
			"status": r.get("status"),
			"creation": r.get("creation"),
			"error": (r.get("exc_info") or "").strip().splitlines()[-1:] or [""],
		}
		for r in rows
	]


def failed_scheduled(limit: int = 50) -> list[dict]:
	rows = frappe.get_all(
		"Scheduled Job Log",
		filters={"status": "Failed"},
		fields=["name", "scheduled_job_type", "creation", "details"],
		order_by="creation desc",
		limit=limit,
	)
	out = []
	for r in rows:
		method = frappe.db.get_value("Scheduled Job Type", r.scheduled_job_type, "method")
		last = (r.details or "").strip().splitlines()
		out.append(
			{
				"log": r.name,
				"job_type": r.scheduled_job_type,
				"method": method,
				"creation": r.creation,
				"error": last[-1] if last else "",
				"retryable": bool(method and method.startswith(APP_PREFIX)),
			}
		)
	return out


def overview() -> dict:
	failed = _rq_jobs("failed")
	queued = _rq_jobs("queued")
	return {
		"queued": len(queued),
		"started": len(_rq_jobs("started")),
		"failed": len(failed),
		"failed_jobs": failed,
		"queued_jobs": queued[:20],
		"failed_scheduled": failed_scheduled(),
	}


def retry(job_type: str) -> str:
	"""Run a failed scheduled job of this app again now. Returns the method name."""
	method = frappe.db.get_value("Scheduled Job Type", job_type, "method")
	if not method or not method.startswith(APP_PREFIX):
		frappe.throw(_("Only scheduled jobs of this app can be retried here"))
	if not frappe.db.exists("Scheduled Job Log", {"scheduled_job_type": job_type, "status": "Failed"}):
		frappe.throw(_("That job has not failed"))
	frappe.get_doc("Scheduled Job Type", job_type).enqueue(force=True)
	return method
