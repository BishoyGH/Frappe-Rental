---
title: "Settings, roles and administration"
sidebar:
  order: 10
---

## Settings (bottom of the sidebar)

The **Settings** page has three parts: **Notifications** (which event alerts which role, in the app, by email or both; **Add rule**, **Remove**, **Save**), **Alert escalation** (escalate unread alerts after N hours, 0 = off) and **Branding** (brand name, accent colour, logo). Accounting settings (default company, price list, hold expiry, grace period and late fee rate, the five rental accounts) are in **Rental Settings** in the ERPNext Desk.

## Roles

| Role | Typical user | What they do |
|---|---|---|
| Rental Admin | Owner, IT | Everything, plus settings, roles, presets and imports |
| Rental Manager | Operations manager | Items, units, rate cards, contracts, dashboards, approvals; moves drafts and holds on the calendar |
| Rental Agent | Front desk | Availability, bookings, hand-out and return, deposits, cancellations |
| Rental Accountant | Accounts | Reviews invoices and credit notes; posted invoices are never edited |
| Rental Provider | Photographer, technician, guide | Sees their schedule, logs time, completes visits |
| Rental Customer | The customer | Portal: books and pays, signs contracts, requests visits |

## Set up the company

- **Setup > Item types** and **Setup > Industries**: rules per kind of rental, and 158 ready-made industries. Install from the staff app, from the Desk (Rental Type list, *Industry Presets*), or with `bench --site <site> rental-install-industries`.
- **Setup > Import data**: bring items, units and customers in from CSV, with a dry run first.
- **Setup > Email templates**: the wording of customer emails.
- **Setup > Booking widget**: paste a snippet into your website to show a booking form.
- **Setup > Webhooks** and **API access**: connect other systems; see [API](/Frappe-Rental/manual/11-api/).
- **Setup > Notification log**, **Archive**, **System status**: what was sent, old records, and health checks.

Make sure the scheduler is on: `bench --site <site> enable-scheduler`. It expires holds, flags overdue returns, creates due invoices and sends reminders.

## Accounting

Everything posts through standard ERPNext documents; there is no separate rental ledger.

- Confirming a booking creates a **Sales Order**. Invoices follow the billing plan and become **Sales Invoices**. Changes never edit a posted invoice; a shortening or cancellation issues a **Credit Note**.
- **Deposits** move by Journal Entry: collect (bank to *Customer Deposits (Rental)*), apply to an invoice, refund, or forfeit to *Deposit Forfeiture Income*.
- Extra charges (late fees, damage, delivery, overage, timesheet hours) wait as billable events and join the next invoice.
- Each location gets a cost centre, and invoices carry the *Rental Item Type* dimension, so profit by branch and by type comes from standard reports.
- **Billing and cash > Deferred revenue** shows income recognised over the service dates for advance-billed periods.

## Upgrading

Back up, update the app, run `bench migrate`. Frappe Rental supports v15 and v16 with the same code; see [Frappe v15 and v16](https://github.com/BishoyGH/Frappe-Rental/blob/main/website/src/content/docs/reference/compatibility.md).
