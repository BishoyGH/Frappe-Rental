# Frappe Rental

Rent anything with ERPNext: resources (halls, cars, tools, copiers) and services (guard posts, cleaning). One engine, set up per **Rental Type** in the Desk with no code.

It builds on native Frappe and ERPNext documents wherever they can do the job: Items and Serial Nos, Locations and Warehouses, Tasks and Timesheets, Issues, Sales Invoices and Payment Entries. Our own DocTypes stay only where native cannot express the behaviour, with the reason in the manual's decisions page.

## What you get

- **Rental Order**: one document for the reservation and the agreement (period or open-ended, lines, billing schedule, deposit, terms, renewal).
- **Availability engine**: overlap checks, buffers, holds, blocks, waitlist.
- **Pricing**: rate cards with seasons, stay rules, proration, rounding, default prices per machine kind and overage tiers.
- **Handover and return** with checklists, signature and stock movement; **meters** (one counter per machine) and extra-use charges that wait for approval.
- **Visits, cleaning rounds and guard shifts** as Tasks, hours as Timesheets, problems as Issues.
- **Billing**: recurring and one-off Sales Invoices, payment terms, cancellation policies, deposits.
- **Staff app** at `/rental`: 11 screens and the order page. Six Script Reports in the Rental workspace.
- Runs on Frappe and ERPNext **v15 and v16** from one codebase. English and Arabic (RTL).

## Install

```
bench get-app https://github.com/BishoyGH/Frappe-Rental
bench --site <site> install-app frappe_rental
bench --site <site> execute frappe_rental.services.setup.sample_data.seed_demo   # optional sample data
```

ERPNext must be installed on the site first. Then follow the manual's *Your first booking in ten minutes*.

## Documentation

The manual is in `website/src/content/docs/manual/` and is published from there.

## Develop

See `CLAUDE.md`, `ci/versions.yml` (versions) and `scripts/cloud-bench.sh`.
