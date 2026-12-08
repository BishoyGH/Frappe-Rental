"""Bench commands for Frappe Rental."""

import click
from frappe.commands import get_site, pass_context


@click.command("rental-demo")
@click.option("--with-bookings", is_flag=True, help="Also create a sample held booking")
@click.option("--basic", is_flag=True, help="Only the Device and Apartment presets")
@pass_context
def rental_demo(context, with_bookings=False, basic=False):
	"""Create demo data for every preset (safe to run twice)."""
	import frappe

	site = get_site(context)
	frappe.init(site=site)
	frappe.connect()
	try:
		from frappe_rental.services.setup.demo import make_demo, make_full_demo

		if frappe.conf.allow_tests:
			click.echo(
				"Warning: this site allows tests. Demo data makes some tests fail here; "
				"use a separate site (scripts/demo-site.sh).",
				err=True,
			)

		out = (make_demo if basic else make_full_demo)(with_bookings=with_bookings)
		frappe.db.commit()
		click.echo(f"Demo data ready: {len(out['items'])} items, {len(out['customers'])} customers")
	finally:
		frappe.destroy()


@click.command("rental-install-industries")
@click.option("--category", help="Only this category, for example Vehicles")
@click.option("--lang", help="Language of the names and terms, for example ar (default: English)")
@click.argument("keys", nargs=-1)
@pass_context
def rental_install_industries(context, keys, category=None, lang=None):
	"""Install industry presets (all, one category, or the given keys). Safe to run twice."""
	import frappe

	site = get_site(context)
	frappe.init(site=site)
	frappe.connect()
	try:
		from frappe_rental.services.setup.industry_presets import install

		created = install(list(keys) or None, category, lang or "en")
		frappe.db.commit()
		click.echo(f"Installed {len(created)} industry presets")
	finally:
		frappe.destroy()


@click.command("rental-seed")
@click.argument("profile", type=click.Choice(["small", "hotel", "equipment", "load"]))
@click.option("--count", type=int, help="Bookings to create (hotel and equipment 30, load 100000)")
@pass_context
def rental_seed(context, profile, count=None):
	"""Load a seed data profile: small, hotel, equipment or load. Safe to run twice."""
	import frappe

	site = get_site(context)
	frappe.init(site=site)
	frappe.connect()
	try:
		from frappe_rental.services.setup.seed_profiles import seed

		out = seed(profile, count)
		frappe.db.commit()
		click.echo(f"Seed profile {profile} ready: {out}")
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


commands = [rental_demo, rental_install_industries, rental_seed, rental_db_maintenance]
