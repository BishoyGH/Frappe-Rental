app_name = "frappe_rental"
app_title = "Frappe Rental"
app_publisher = "Frappe Rental contributors"
app_description = "Generic rental engine for ERPNext: rent resources and services"
app_email = "noreply@example.com"
app_license = "gpl-3.0"
required_apps = ["erpnext"]

after_install = "frappe_rental.install.after_install"
before_uninstall = "frappe_rental.services.uninstall.before_uninstall"
after_migrate = ["frappe_rental.install.after_migrate"]

doc_events = {
	"Webhook": {"validate": "frappe_rental.services.webhooks.validate"},
	"Auto Email Report": {"validate": "frappe_rental.services.scheduled_reports.validate"},
	**{
		dt: {"after_insert": "frappe_rental.services.onboarding.on_insert"}
		for dt in (
			"Rental Type",
			"Rental Rate Card",
			"Rental Item",
			"Rental Unit",
			"Rental Booking",
			"Rental Alert Rule",
			"Rental Contract",
		)
	},
	"Sales Invoice": {
		"before_insert": [
			"frappe_rental.services.split_billing.invoice_before_insert",
			"frappe_rental.services.credit.invoice_before_insert",
		],
		"after_insert": [
			"frappe_rental.services.split_billing.invoice_after_insert",
			"frappe_rental.services.credit.invoice_after_insert",
		],
		"on_submit": "frappe_rental.services.split_billing.invoice_on_submit",
		"on_cancel": [
			"frappe_rental.services.credit.invoice_on_cancel",
			"frappe_rental.services.split_billing.invoice_on_cancel",
		],
	},
	"Rental Settings": {
		"validate": "frappe_rental.services.secret_rotation.settings_validate",
		"on_update": "frappe_rental.services.secret_rotation.settings_on_update",
	},
	"Company": {"after_insert": "frappe_rental.install.company_after_insert"},
	"Communication": {"after_insert": "frappe_rental.services.inbound_email.on_communication"},
	"Item": {"on_update": "frappe_rental.services.rental_item.item_on_update"},
	"Timesheet": {
		"before_submit": "frappe_rental.services.timesheets.before_submit",
		"on_submit": [
			"frappe_rental.services.provider.on_timesheet_submit",
			"frappe_rental.services.visit_parts.on_timesheet_submit",
		],
		"on_cancel": "frappe_rental.services.timesheets.on_cancel",
	},
}


def _also(doctype: str, events: tuple[str, ...], handler: str) -> None:
	"""Add ``handler`` to ``events`` of ``doctype`` without replacing handlers registered above."""
	table = doc_events.setdefault(doctype, {})
	for event in events:
		current = table.get(event, [])
		table[event] = [*([current] if isinstance(current, str) else current), handler]


# Anything that changes which units are free invalidates the cached availability searches (F181).
for _doctype in ("Rental Unit", "Rental Item", "Rental Type", "Rental Availability Cache"):
	_also(
		_doctype, ("after_insert", "on_update", "on_trash"), "frappe_rental.services.search_cache.invalidate"
	)

for _doctype in ("Rental Booking", "Customer", "Rental Unit", "Rental Item"):
	_also(_doctype, ("after_insert", "on_update", "on_trash"), "frappe_rental.services.fuzzy_index.bump")

setup_wizard_complete = "frappe_rental.install.setup_wizard_complete"

jinja = {
	"methods": [
		"frappe_rental.services.unit.qr_data_uri",
		"frappe_rental.services.calendars.date_with_calendar",
		"frappe_rental.services.numerals.show",
	]
}

# Other apps may append dotted paths to fn(request, result) -> result to adjust quotes.
rental_pricing_hooks = []

# Handlers called with (event, log) each time a rental event fires (see docs/EVENTS.md).
rental_event_handlers = [
	"frappe_rental.services.loyalty.on_event",
	"frappe_rental.services.referrals.on_event",
]

scheduler_events = {
	"cron": {
		"*/5 * * * *": [
			"frappe_rental.services.lifecycle.expire_holds",
			"frappe_rental.services.events.remind_expiring_holds",
		]
	},
	"daily": [
		"frappe_rental.services.invoicing.run_due_invoices",
		"frappe_rental.services.statement.send_reminders",
		"frappe_rental.services.waitlist.expire",
		"frappe_rental.services.esign.remind_unsigned",
		"frappe_rental.services.renewal.run",
		"frappe_rental.services.maintenance.run",
		"frappe_rental.services.guest_notices.run",
		"frappe_rental.services.digest.send_daily",
		"frappe_rental.services.digest.send_weekly",
		"frappe_rental.services.unit_expiry.check",
		"frappe_rental.services.retention.purge_expired",
		"frappe_rental.services.milestones.run",
		"frappe_rental.services.gift_cards.expire",
		"frappe_rental.services.payment_plans.mark_overdue",
		"frappe_rental.services.quotes.expire",
		"frappe_rental.services.anomalies.run",
		"frappe_rental.services.meter_periods.run",
		"frappe_rental.services.meter_periods.remind",
		"frappe_rental.services.guarding.licence_alerts",
		"frappe_rental.services.guard_billing.run",
		"frappe_rental.services.cleaning.run",
		"frappe_rental.services.cleaning.bill_month",
		"frappe_rental.services.secret_rotation.remind",
		"frappe_rental.services.api_keys.purge_usage",
		"frappe_rental.services.booking_archive.run_due",
	],
	"hourly": [
		"frappe_rental.services.guarding.mark_absent",
		"frappe_rental.services.lifecycle.mark_no_shows",
		"frappe_rental.services.handover.check_overdue",
		"frappe_rental.services.visits.check_sla",
		"frappe_rental.services.housekeeping.check_overdue",
		"frappe_rental.services.ical.sync_all",
		"frappe_rental.services.staff_alerts.escalate_unread",
	],
}

before_request = ["frappe_rental.services.ip_allowlist.check"]
after_request = ["frappe_rental.services.embed.after_request"]

page_renderer = ["frappe_rental.pwa.ServiceWorkerRenderer"]

website_route_rules = [{"from_route": "/rental/<path:app_path>", "to_route": "rental"}]
