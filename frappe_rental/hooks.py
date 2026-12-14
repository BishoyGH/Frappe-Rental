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
	**{
		dt: {"after_insert": "frappe_rental.services.setup.onboarding.on_insert"}
		for dt in (
			"Rental Type",
			"Rental Rate Card",
			"Rental Unit",
			"Rental Order",
			"Rental Alert Rule",
		)
	},
	"Sales Invoice": {"on_cancel": "frappe_rental.services.orders.invoicing.on_invoice_cancel"},
	"Payment Entry": {
		"on_submit": "frappe_rental.services.orders.invoicing.on_payment_entry",
		"on_cancel": "frappe_rental.services.orders.invoicing.on_payment_entry",
	},
	"Location": {
		"validate": "frappe_rental.services.core.location.validate",
		"after_insert": "frappe_rental.services.core.location.after_insert",
	},
	"Company": {"after_insert": "frappe_rental.install.company_after_insert"},
	"Item": {
		"before_insert": "frappe_rental.services.core.rental_item.before_insert",
		"before_validate": "frappe_rental.services.core.rental_item.before_validate",
		"validate": "frappe_rental.services.core.rental_item.validate",
	},
}


def _also(doctype: str, events: tuple[str, ...], handler: str) -> None:
	"""Add ``handler`` to ``events`` of ``doctype`` without replacing handlers registered above."""
	table = doc_events.setdefault(doctype, {})
	for event in events:
		current = table.get(event, [])
		table[event] = [*([current] if isinstance(current, str) else current), handler]


# Anything that changes which units are free invalidates the cached availability searches (F181).
for _doctype in ("Rental Unit", "Item", "Rental Type", "Rental Availability Cache"):
	_also(
		_doctype,
		("after_insert", "on_update", "on_trash"),
		"frappe_rental.services.core.search_cache.invalidate",
	)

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

scheduler_events = {
	"cron": {
		"*/5 * * * *": [
			"frappe_rental.services.orders.lifecycle.expire_holds",
			"frappe_rental.services.operations.events.remind_expiring_holds",
		]
	},
	"daily": [
		"frappe_rental.services.orders.invoicing.run_due",
		"frappe_rental.services.orders.renewal.run",
		"frappe_rental.services.orders.lifecycle.complete_ended",
		"frappe_rental.services.core.unit_expiry.check",
		"frappe_rental.services.orders.waitlist.daily",
		"frappe_rental.services.orders.visits.plan_due",
	],
}


page_renderer = ["frappe_rental.pwa.ServiceWorkerRenderer"]

website_route_rules = [{"from_route": "/rental/<path:app_path>", "to_route": "rental"}]
