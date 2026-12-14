# Changelog

Versions follow semantic versioning. Schema changes ship as DocType JSON, so `bench migrate` is the whole upgrade.

## 2.1.0

Native-first refactor (Phases 0 to 3). No function was dropped; each removal has a parity table on the decisions page.

- Phase 0: error fixes and stabilisation (E01-E07).
- Phase 1: the staff API moves onto native DocType methods (`run_doc_method`); the flat `api` module keeps only what is not bound to one document.
- Phase 2: Orders, Visits, Items and Units are native Desk list views and the Reports entry is the Rental workspace; the staff app keeps Today, Calendar, Availability, New booking, Handover, Inbox, Settings and the order page.
- Phase 3: the Rental Item DocType is merged into the ERPNext Item (custom fields and tables on Item, `rental_item` links now point at Item). The other native candidates were reviewed and kept, with reasons on the decisions page. Removed the unused guest profile and customer settings helpers.
- Manual refreshed to match: screen reference lists the native views and the Item merge. Figures of the native Desk lists are not included because the build sandbox has no built Desk assets.

- Phase 3: the Rental Item DocType is merged into the ERPNext Item (custom fields and tables on Item, `rental_item` links now point at Item). No feature dropped; parity table on the decisions page.
- Phase 3 review of the other native candidates: all kept with reasons on the decisions page. Removed the unused guest profile and customer settings helpers.

## 2.0.0

The native-first rewrite (steps R0 to R8). The state before is the commit `359b77e` (the planned `legacy-v0` tag could not be pushed). Runs unchanged on Frappe and ERPNext v15 and v16.

- Release (R8): the manual is rewritten for the new model, with figures regenerated from a demo site (`scripts/cloud-bench.sh manual 16`), a ten-minute first-booking page and six scenarios (hall by the hour, car by the day with meter overage, tool by the week, copiers monthly with one counter per machine, guard post billed from Timesheets, cleaning site). The decisions page lists what is native and what stays ours, with the reasons.
- Sample data: `bench --site <site> execute frappe_rental.services.setup.sample_data.seed_demo` creates the six starter setups with rate cards, items, units and a customer, and is safe to run twice.
- Guard posts: *Bill Timesheets* on an order queues one charge per Timesheet at the hourly rate.
- The six scenarios run end to end as tests on both versions (`tests/test_scenarios.py`).
- Counts: 50 DocTypes (29 documents and 21 child tables), 11 staff screens plus the order page, 6 Script Reports, 19 API methods.

- Native-first rewrite, step R1: removed the Growth pack (gift cards, loyalty, referrals, reviews, wishlist, promo codes, quotes), the niche wizard, Industries, Template gallery and all industry presets, the Cleaning, Guarding, Machines and Meters and Housekeeping modules, maintenance plans and inspections, the nine report pages and the report builder, the whole `frappe_rental.api` surface, the customer portal and public site, e-signature by link, magic links, API keys, the staff app screens and their e2e specs, screenshots and manual chapters. The engine (availability, rate card, pricing, proration, cancellation) and the compat layer stay for the next steps. The state before is tagged `legacy-v0`.

- Native-first rewrite, step R6: the staff app is rebuilt as 11 screens (Today, Calendar, Availability, New booking in three steps, Orders, Handover, Visits, Inbox, Catalogue, Reports, Settings) plus the order page, on a new small `frappe_rental.api`. The Rental workspace gains Active Orders and Charges To Approve cards and links to the six Script Reports. No customer portal or public site.

## 1.0.0

First stable release. Runs unchanged on Frappe and ERPNext v15 and v16.

- Rental engine: types, items, units, rate cards and seasons, availability with holds and no double booking, pricing with charges, deposits, cancellation policies, handover and return with damage reports, housekeeping, metering, waitlist, blocks.
- ERPNext link: Sales Invoices, Payment Entries and deposit journal entries; invoicing for bookings, contracts and schedules.
- Contracts: terms templates and clauses, e-signature with email code, countersign and signed PDF, billing plans, allocations and call-off, visits with service levels, amendments, renewal.
- Staff app (Vue): bookings, calendar, availability, contracts, handovers, setup screens, settings with staff alerts.
- Customer site: public rentals pages, booking flow with guest checkout, My bookings and My contracts.
- Staff alerts: in-app alerts by role for damage, SLA breaches, overdue returns and housekeeping, with optional email; rules in Rental Settings.
- Security: guest endpoints allowlisted and rate limited, state changes POST only, fuzz tests, dependency audit and secrets scan in CI.
- Arabic translation and right-to-left layout.

## 0.2.0

Contracts, billing plans, call-off allocations, service visits, e-signature and renewals (phase 4).

## 0.1.0

Core rental engine, staff app, public site, payments and My bookings (phases 1 to 3).
