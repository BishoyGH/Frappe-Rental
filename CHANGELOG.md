# Changelog

Versions follow semantic versioning. Schema changes ship as DocType JSON, so `bench migrate` is the whole upgrade.

## Unreleased

- Industry presets: 158 ready-made Rental Types in 15 categories (cars to coworking to medical equipment), with deposit rules, terms, custom fields and handover checklists. Rental Types gain Minute, Year and Use time units, more meter units, a handover checklist and terminology. An Industries page in the staff app (Setup) lets you search, filter and install presets. See `docs/INDUSTRIES.md`.
- Native Frappe onboarding: Module Onboarding "Rental" with seven Create Entry steps (type, rate card, item, units, booking, staff alert, contract) shown on the Rental workspace, completion kept in step with the data however records are created, and a Getting started page in the staff app.

## 1.0.0

First stable release. Runs unchanged on Frappe and ERPNext v15 and v16.

- Rental engine: types, items, units, rate cards and seasons, availability with holds and no double booking, pricing with charges, deposits, cancellation policies, handover and return with damage reports, housekeeping, metering, waitlist, blocks.
- ERPNext link: Sales Invoices, Payment Entries and deposit journal entries; invoicing for bookings, contracts and schedules.
- Contracts: terms templates and clauses, e-signature with email code, countersign and signed PDF, billing plans, allocations and call-off, visits with service levels, amendments, renewal.
- Staff app (Vue): bookings, calendar, availability, contracts, handovers, setup screens, settings with staff alerts.
- Customer site: public rentals pages, booking flow with guest checkout, online payment through Stripe with a signed webhook, My bookings and My contracts.
- Staff alerts: in-app alerts by role for damage, SLA breaches, overdue returns and housekeeping, with optional email; rules in Rental Settings.
- Security: guest endpoints allowlisted and rate limited, state changes POST only, fuzz tests, dependency audit and secrets scan in CI.
- Arabic translation and right-to-left layout.

## 0.2.0

Contracts, billing plans, call-off allocations, service visits, e-signature and renewals (phase 4).

## 0.1.0

Core rental engine, staff app, public site, payments and My bookings (phases 1 to 3).
