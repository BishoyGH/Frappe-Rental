---
title: "Screen reference"
sidebar:
  order: 12
---

The staff app at `/rental` has 11 screens in the sidebar, plus the order page they open. Every screen talks only to `frappe_rental.api` and works on documents that ERPNext already knows (Rental Order, Task, Timesheet, Issue, Customer).

| Screen | What it is |
|---|---|
| Today | What starts, ends and is overdue today, what is running, and requests still waiting for a unit (the `unfilled` list). |
| Calendar | A month grid of live orders. Click an order to open it. |
| Availability | Pick a period and a type: the free units with their price. |
| New booking | The booking flow in three steps: what (customer, type, item), dates (checked against availability), confirm (save a draft, hold, or confirm). It creates a Rental Order. |
| Orders | All orders with search and a status filter. |
| Handover | Check units out to a customer or take them back: condition, meter reading, checklist and signature, on top of Rental Handover. |
| Visits | Service visits, rounds and shifts: Tasks linked to an order. |
| Inbox | What waits for a decision: approval requests, unapproved damage and other charges, and unfilled line requests. |
| Catalogue | Rental items and units with their status. |
| Reports | Numbers at a glance and links to the Script Reports (availability, occupancy, revenue, overdue returns, unit history, asset ROI) and the Rental workspace. |
| Settings | Shortcuts to the Desk forms where setup lives. |

The order page (opened from Orders, Calendar or the Today board) shows lines, money and handovers, with Hold, Confirm, Sign, Handover, Complete and Cancel buttons.

Everything else is done in the ERPNext Desk: the **Rental** workspaces list the rental documents (types, items, units, rate cards, orders, deposits, billable events).

## Figures

![Today](/Frappe-Rental/figures/today.png)

![Calendar](/Frappe-Rental/figures/calendar.png)

![Availability](/Frappe-Rental/figures/availability.png)

![New booking](/Frappe-Rental/figures/book-1.png)

![Orders](/Frappe-Rental/figures/orders.png)

![Order page](/Frappe-Rental/figures/order.png)

![Handover](/Frappe-Rental/figures/handover.png)

![Visits](/Frappe-Rental/figures/visits.png)

![Inbox](/Frappe-Rental/figures/inbox.png)

![Catalogue](/Frappe-Rental/figures/catalogue.png)

![Reports](/Frappe-Rental/figures/reports.png)

![Settings](/Frappe-Rental/figures/settings.png)

The figures are regenerated from a demo site with `scripts/cloud-bench.sh manual 16`.
