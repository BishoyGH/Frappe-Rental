app_name = "frappe_rental"
app_title = "Frappe Rental"
app_publisher = "Frappe Rental contributors"
app_description = "Generic rental engine for ERPNext: rent resources and services"
app_email = "noreply@example.com"
app_license = "gpl-3.0"
required_apps = ["erpnext"]

after_install = "frappe_rental.install.after_install"
before_uninstall = "frappe_rental.services.setup.uninstall.before_uninstall"
after_migrate = ["frappe_rental.install.after_migrate"]

doc_events = {
	"Webhook": {"validate": "frappe_rental.services.operations.webhooks.validate"},
	"Auto Email Report": {"validate": "frappe_rental.services.operations.scheduled_reports.validate"},
	**{
		dt: {"after_insert": "frappe_rental.services.setup.onboarding.on_insert"}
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
			"frappe_rental.services.billing.split_billing.invoice_before_insert",
			"frappe_rental.services.core.credit.invoice_before_insert",
		],
		"after_insert": [
			"frappe_rental.services.billing.split_billing.invoice_after_insert",
			"frappe_rental.services.core.credit.invoice_after_insert",
		],
		"on_submit": "frappe_rental.services.billing.split_billing.invoice_on_submit",
		"on_cancel": [
			"frappe_rental.services.core.credit.invoice_on_cancel",
			"frappe_rental.services.billing.split_billing.invoice_on_cancel",
		],
	},
	"Rental Settings": {
		"validate": "frappe_rental.services.setup.secret_rotation.settings_validate",
		"on_update": "frappe_rental.services.setup.secret_rotation.settings_on_update",
	},
	"Company": {"after_insert": "frappe_rental.install.company_after_insert"},
	"Communication": {"after_insert": "frappe_rental.services.operations.inbound_email.on_communication"},
	"Item": {"on_update": "frappe_rental.services.core.rental_item.item_on_update"},
	"Timesheet": {
		"before_submit": "frappe_rental.services.contracts.timesheets.before_submit",
		"on_submit": [
			"frappe_rental.services.machines.provider.on_timesheet_submit",
			"frappe_rental.services.machines.visit_parts.on_timesheet_submit",
		],
		"on_cancel": "frappe_rental.services.contracts.timesheets.on_cancel",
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
		_doctype,
		("after_insert", "on_update", "on_trash"),
		"frappe_rental.services.core.search_cache.invalidate",
	)

for _doctype in ("Rental Booking", "Customer", "Rental Unit", "Rental Item"):
	_also(_doctype, ("after_insert", "on_update", "on_trash"), "frappe_rental.services.core.fuzzy_index.bump")

setup_wizard_complete = "frappe_rental.install.setup_wizard_complete"

jinja = {
	"methods": [
		"frappe_rental.services.core.unit.qr_data_uri",
		"frappe_rental.services.core.calendars.date_with_calendar",
		"frappe_rental.services.setup.numerals.show",
	]
}

# Other apps may append dotted paths to fn(request, result) -> result to adjust quotes.
rental_pricing_hooks = []

# Handlers called with (event, log) each time a rental event fires (see website/src/content/docs/reference/events.md).
rental_event_handlers = [
	"frappe_rental.services.core.loyalty.on_event",
	"frappe_rental.services.core.referrals.on_event",
]

scheduler_events = {
	"cron": {
		"*/5 * * * *": [
			"frappe_rental.services.core.lifecycle.expire_holds",
			"frappe_rental.services.operations.events.remind_expiring_holds",
		]
	},
	"daily": [
		"frappe_rental.services.billing.invoicing.run_due_invoices",
		"frappe_rental.services.billing.statement.send_reminders",
		"frappe_rental.services.core.waitlist.expire",
		"frappe_rental.services.contracts.esign.remind_unsigned",
		"frappe_rental.services.contracts.renewal.run",
		"frappe_rental.services.operations.maintenance.run",
		"frappe_rental.services.core.guest_notices.run",
		"frappe_rental.services.operations.digest.send_daily",
		"frappe_rental.services.operations.digest.send_weekly",
		"frappe_rental.services.core.unit_expiry.check",
		"frappe_rental.services.setup.retention.purge_expired",
		"frappe_rental.services.contracts.milestones.run",
		"frappe_rental.services.core.gift_cards.expire",
		"frappe_rental.services.contracts.payment_plans.mark_overdue",
		"frappe_rental.services.core.quotes.expire",
		"frappe_rental.services.operations.anomalies.run",
		"frappe_rental.services.machines.meter_periods.run",
		"frappe_rental.services.machines.meter_periods.remind",
		"frappe_rental.services.guarding.guarding.licence_alerts",
		"frappe_rental.services.guarding.guard_billing.run",
		"frappe_rental.services.cleaning.cleaning.run",
		"frappe_rental.services.cleaning.cleaning.bill_month",
		"frappe_rental.services.setup.secret_rotation.remind",
		"frappe_rental.services.setup.api_keys.purge_usage",
		"frappe_rental.services.core.booking_archive.run_due",
	],
	"hourly": [
		"frappe_rental.services.guarding.guarding.mark_absent",
		"frappe_rental.services.core.lifecycle.mark_no_shows",
		"frappe_rental.services.core.handover.check_overdue",
		"frappe_rental.services.operations.visits.check_sla",
		"frappe_rental.services.operations.housekeeping.check_overdue",
		"frappe_rental.services.core.ical.sync_all",
		"frappe_rental.services.core.staff_alerts.escalate_unread",
	],
}

before_request = ["frappe_rental.services.setup.ip_allowlist.check"]
after_request = ["frappe_rental.services.core.embed.after_request"]

page_renderer = ["frappe_rental.pwa.ServiceWorkerRenderer"]

website_route_rules = [{"from_route": "/rental/<path:app_path>", "to_route": "rental"}]
