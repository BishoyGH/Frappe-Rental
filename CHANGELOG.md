# Changelog

Versions follow semantic versioning. Schema changes ship as DocType JSON, so `bench migrate` is the whole upgrade.

## Unreleased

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
