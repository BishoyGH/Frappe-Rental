# Frappe Rental

Generic rental engine for ERPNext: rent resources and services (apartments, rooms, devices, storage units, photographers, maintenance contracts). See `website/src/content/docs/reference/plan.md`.

## Supported versions

Frappe and ERPNext **v15 and v16** from one codebase. Toolchain details: `website/src/content/docs/reference/dev.md` and `ci/versions.yml`.

## Install

```
# v15 bench
bench get-app https://github.com/BishoyGH/Frappe-Rental
bench --site <site> install-app frappe_rental

# v16 bench: identical commands on a bench created with frappe version-16
```

ERPNext must be installed on the site first. To create dev benches see `website/src/content/docs/reference/dev.md`.

## Features

### Core rental engine
- Rent anything: resources (units) and services (providers), with your own item types and custom fields.
- Locations (tree, timezone, cost centre), rental types, items linked to ERPNext Items, units with codes, barcodes and QR.
- 158 industry presets (vehicles, equipment, property, events, medical and more) plus a guided setup wizard and sample data. See the Industry presets section of `website/src/content/docs/reference/presets.md`.
- Availability engine with overlap checks, buffers, holds that expire, blocks for maintenance or owner use, overbooking per type, waitlist and substitutions.
- Booking lifecycle: hold, confirm, cancel, recurring series, group and multi-unit bookings, templates, book again, split and merge, quotes with a public accept link, amendment history, no-show detection, auto-assign best unit.
- Minimum and maximum stay rules, turnover days, sources, tags and colour labels, customer preferences.

### Staff app (`/rental`)
- Dashboard, today board, bookings list and detail, calendar (week, month, grouping, drag to book or move), availability search.
- Setup screens for item types, items, units and customers; customer 360 and unit 360 pages.
- Global search and command palette, saved filters, activity feed, inline edit, undo toast, bulk actions, CSV export.
- Role-based home screens, technician view ("My jobs"), mobile today view with swipe actions, installable PWA.
- Housekeeping checklists with photo proof, document verification queue, customer issues, approvals, time requests, cash drawer, write-off wizard.
- Dark mode, high contrast, reduced motion, low-bandwidth mode, plain-language mode, Hijri date display.

### Customer portal and public site
- Public catalogue and item pages with SEO data, galleries, reviews and an availability widget, in several languages.
- Guest booking flow (dates, extras, upsells, details, sign, pay) with a display-currency preview.
- My bookings: change dates, cancel with refund preview, extend, buy add-ons, message staff, report an issue, leave a review, download documents.
- My account (credit, points, referral, documents) and My contracts with e-signature.
- Self check-in, magic-link login, saved companions and wishlist.

### Pricing
- Rate cards (unit, season, weekday, customer group), editor with season grid, seasons and holiday import.
- Promo codes, last-minute and early-bird rules, length-of-stay discounts, packages, corporate rate agreements.
- Dynamic pricing by occupancy, demand suggestions, price simulator, bulk price update with preview, price change log with rollback.
- Extra charges, tourist tax, tax rules per location and customer, rounding rules, multi-currency quotes with a locked rate.

### Contracts
- Clause library with versions and comparison, terms templates, structured contracts with lifecycle and snapshots.
- E-signature (typed or drawn), counter-signature and signed PDF.
- Allocations, call-off bookings and entitlements, renewal and termination, renewal proposals, amendments with approval.
- Provider scheduling, maintenance visits, multi-site schedules, milestones, service levels with credits, provider payouts, bulk contract generation, rent escalation.

### Billing, deposits and payments
- Billing plans and schedules for every frequency, daily invoicing job, consolidated invoices, metered usage with allowance and overage.
- Statements of account, dunning ladder, credit balance, invoice preview, pause and resume, proration, recurring extras, billing calendar.
- Deposits with collection, settlement and refund approval, waiver fee, cancellation policies with fees and credit notes.
- Payment plans, gift cards, loyalty points, referrals, cash sessions, deferred revenue, accounting export.

### Handovers and assets
- Scan-first handover and return with checklists, photos, signature, geolocation, fuel and odometer, voice notes and photo markup.
- Damage reports with estimate, approval and settlement; inspection templates.
- Preventive maintenance, work orders, unit lifecycle and cost, warranty, documents with expiry, out-of-service cascade.

### Reports and analytics
- Availability, occupancy, utilisation, revenue and overdue reports; report builder; scheduled reports by email.
- Business reports: ready-made report packs and dashboard cards per kind of business (security guarding, cleaning, machines and printers, vehicles, equipment and tools, halls and events, housing and stays, services), switched on by the industries you install, with a saved period per user and CSV export.
- Forecast, RevPAR and ADR, cohorts, channels, cancellations, damage cost, heatmap, price vs demand, margin, deposit ageing, tax summary, funnel.

### Notifications and integrations
- Email notifications with an editable template editor, preferences, escalation, digests and a notification log.
- Public REST API v1 with scoped keys, usage metering, OpenAPI spec and a TypeScript client, secrets rotation reminders, signed outgoing webhooks with delivery log, rule engine for automations, calendar invites (ICS).

### Security, quality and operations
- Audit trail, field masking with reveal log, GDPR export and erase, retention policies, consent records, two-factor and IP allow-list, rate limits, idempotent POSTs.
- Redis-cached availability search, fuzzy search box, archive of old bookings, load-test budget in CI, health check, background job and lock dashboards, database maintenance command, import wizard, help centre.
- English and Arabic with RTL, locale-aware formats, translation management screen.
- One codebase for Frappe and ERPNext v15 and v16 with a compat layer, CI matrix, Playwright browser tests and visual regression screens.

Progress details: `website/src/content/docs/reference/tasks.md` and `website/src/content/docs/reference/checkpoint.md`.

## Try it locally

You need a working bench with ERPNext (v15 or v16). See `website/src/content/docs/reference/dev.md` for creating one.

```bash
cd ~/frappe-bench
bench get-app https://github.com/BishoyGH/Frappe-Rental
bench new-site rental.localhost --admin-password admin --install-app erpnext
bench --site rental.localhost install-app frappe_rental
bench build --app frappe_rental        # builds the staff app (needs Node and yarn)
bench --site rental.localhost rental-demo --with-bookings   # optional demo data (Device and Apartment)
bench start
```

Open http://rental.localhost:8000/rental and log in as Administrator.

- **Bookings** at `/rental/bookings`: list, booking page and the new booking form.
- **Calendar** at `/rental/calendar`: drag across days to book, drag a held booking to move it.
- **Availability** at `/rental/availability`: search free units with their price and book them.
- **Item types, Items, Units and Customers** under Catalog and Setup: define your own rental kinds, such as a boat with its own fields.

The usual desk is still at `/app`.

To run the browser tests against a running site:

```bash
cd apps/frappe_rental/e2e && yarn install && npx playwright install chromium
BASE_URL=http://rental.localhost:8000 yarn test
```

The tests need their own fixtures first: `bench --site rental.localhost execute frappe_rental.tests.e2e_fixtures.setup`.

## Licence

GPL-3.0-or-later, see `LICENSE`.
