---
title: "Rental Orders and billing"
sidebar:
  order: 3
---

A **Rental Order** is the one document for a rental. It replaces the old separate booking and contract.

## The order

- **Order tab**: customer, Rental Type, start, end (or *open-ended*), and the lines. Each line is an item and optionally a unit. Prices come from the rate card; the line price can be edited for this customer and then stays fixed (*agreed rate*).
- **Billing tab**: frequency (one-off, weekly, monthly, quarterly, yearly), timing (in advance, in arrears, at confirmation), an optional Payment Terms Template, the deposit and the **billing schedule**, one row per line and billing period.
- **Contract tab**: Terms Template, cancellation policy, signature, auto-renew with notice days and price increase.

## Status

| Status | Meaning |
|---|---|
| Draft | Being prepared. Nothing is reserved. |
| Hold | Units reserved for a short time. It expires by itself. |
| Confirmed | Reserved, schedule planned, terms rendered, first invoice made if it is due. |
| Active | Handed over and running. |
| Completed | Ended. |
| Cancelled | Cancelled under the policy. |

Change the status with the buttons on the order. Editing the field by hand is refused.

## Billing

The daily job invoices every schedule row that is due and creates a native **Sales Invoice** (with the native payment schedule when you set a Payment Terms Template). A rerun never bills twice. Paying the invoice marks the row *Paid*. Open-ended orders are planned one period ahead and extended by the daily job. Prices of a signed order never move when the rate card changes.

Extra use over the included quantity is queued as a **Billable Event**. A manager approves it, and it joins the next invoice.

## Lines supplied after signing

A line can be a **request** (kind, model or role, quantity, price, start date) with status *Requested, Sourcing, Assigned*. The real machine or guard is chosen at handover. Rent and billing start at handover. Cancelling before assignment is free.

## Renewal

*Renew* creates a new confirmed order from the end of the old one, with a percent change or a new price per line. The old order is not touched. Open-ended orders are not renewed.

## Cancellation

The preview shows the fee and the refund under the cancellation policy. Cancelling cancels unpaid invoices, issues credit notes for part-used periods and refunds the deposit as Payment Entries.

## Handover and return

When the customer collects (or you deliver), open a Rental Handover for the order: scan or pick the units, tick the checklist from the Rental Type, take photos and the customer's signature, enter the meter reading, and press Complete. Rent, meters and billing start at that moment, and the order becomes Active. A request line ("two colour copiers") is given the unit you hand over.

On return, make a Return handover. The meter is read and any extra use waits for a manager's approval before it joins the invoice. A unit marked Damaged or Missing becomes an Issue and goes to Maintenance.

## Visits, maintenance and problems

Visits, repairs, cleaning rounds and guard shifts are Tasks linked to the order and the unit. Hours are logged as Timesheets. Take a unit out of service with a block and a repair task; finishing the repair puts it back. If an item is fully booked, add the customer to the Waitlist and they are notified when it frees up. Save an order as a Booking Template to start the next one from it, and use a Package to sell the lines at one price.
