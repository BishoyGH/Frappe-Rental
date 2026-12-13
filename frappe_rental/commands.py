"""Bench commands for Frappe Rental."""

import click
from frappe.commands import get_site, pass_context


@click.command("rental-demo")
@click.option("--with-bookings", is_flag=True, help="Also create a sample held booking")
@pass_context
def rental_demo(context, with_bookings=False):
	"""Create demo data (a Device and an Apartment rental type) (safe to run twice)."""
	import frappe

	site = get_site(context)
	frappe.init(site=site)
	frappe.connect()
	try:
		from frappe_rental.services.setup.demo import make_demo

		if frappe.conf.allow_tests:
			click.echo(
				"Warning: this site allows tests. Demo data makes some tests fail here; "
				"use a separate site (scripts/demo-site.sh).",
				err=True,
			)

		out = make_demo(with_bookings=with_bookings)
		frappe.db.commit()
		click.echo(f"Demo data ready: {len(out['items'])} items, {len(out['customers'])} customers")
	finally:
		frappe.destroy()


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


commands = [rental_demo, rental_db_maintenance]
