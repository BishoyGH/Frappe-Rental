"""Database maintenance for the rental tables (F189): refresh optimizer statistics, never change data."""

import frappe

from frappe_rental.services.setup.modules import MODULES


def rental_tables() -> list[str]:
	names = frappe.get_all("DocType", filters={"module": ["in", MODULES]}, pluck="name")
	return [n for n in names if frappe.db.table_exists(n)]


def run() -> list[str]:
	"""ANALYZE every rental table (MariaDB and Postgres both support it). Returns the tables processed."""
	done = []
	for name in rental_tables():
		frappe.db.sql_ddl(
			f"ANALYZE TABLE `tab{name}`" if frappe.db.db_type == "mariadb" else f'ANALYZE "tab{name}"'
		)
		done.append(name)
	return done
