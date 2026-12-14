"""Bench commands for Frappe Rental."""

import click
from frappe.commands import get_site, pass_context


@click.command("rental-db-maintenance")
@pass_context
def rental_db_maintenance(context):
	"""Refresh optimizer statistics for the rental tables (safe to run any time)."""
	import frappe

	site = get_site(context)
	frappe.init(site=site)
	frappe.connect()
	try:
		from frappe_rental.services.setup.db_maintenance import run

		click.echo(f"Analyzed {len(run())} rental tables")
	finally:
		frappe.destroy()


commands = [rental_db_maintenance]
