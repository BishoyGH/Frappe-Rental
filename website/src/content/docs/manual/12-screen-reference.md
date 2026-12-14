---
title: "Screen reference"
sidebar:
  order: 12
---

The staff app at `/rental` has 7 screens of its own (Today, Calendar, Availability, New booking, Handover, Inbox, Settings), plus the order page. Orders, Visits, Items, Units and Reports open the native Desk lists and the Rental workspace from the same sidebar. Every screen talks only to `frappe_rental.api` and works on documents that ERPNext already knows (Rental Order, Task, Timesheet, Issue, Customer).

| Screen | What it is |
|---|---|
| Today | What starts, ends and is overdue today, what is running, and requests still waiting for a unit (the `unfilled` list). |
| Calendar | A month grid of live orders. Click an order to open it. |
| Availability | Pick a period and a type: the free units with their price. |
| New booking | The booking flow in three steps: what (customer, type, item), dates (checked against availability), confirm (save a draft, hold, or confirm). It creates a Rental Order. |
| Handover | Check units out to a customer or take them back: condition, meter reading, checklist and signature, on top of Rental Handover. |
| Inbox | What waits for a decision: approval requests, unapproved damage and other charges, and unfilled line requests. |
| Settings | Shortcuts to the Desk forms where setup lives. |

The order page (opened from Orders, Calendar or the Today board) shows lines, money and handovers, with Hold, Confirm, Sign, Handover, Complete and Cancel buttons.

Native views that replace the former screens:

| Sidebar entry | Native view |
|---|---|
| Orders | Rental Order list: status colours, search, filters, a New booking button |
| Visits | Task list filtered to tasks linked to an order |
| Items | Item list filtered to rental items (an Item with a Rental Type; the former Rental Item is merged into Item, nothing dropped) |
| Units | Rental Unit list with status colours and filters |
| Reports | The Rental workspace: number cards (active orders, overdue returns, revenue this month, deposits held) and the Script Reports |

The Inbox stays a custom screen because it joins three different lists (approval requests, charges, unfilled requests) that no single native list can show.

Everything else is done in the ERPNext Desk: the **Rental** workspaces list the rental documents (types, items, units, rate cards, orders, deposits, billable events).

## Figures

The native Desk lists (Orders, Visits, Items, Units) and the Rental workspace are standard ERPNext views, so they are not repeated here; open them from the sidebar. Figures of the custom screens follow.

![Today](/Frappe-Rental/figures/today.png)

![Calendar](/Frappe-Rental/figures/calendar.png)

![Availability](/Frappe-Rental/figures/availability.png)

![New booking](/Frappe-Rental/figures/book-1.png)

![Order page](/Frappe-Rental/figures/order.png)

![Handover](/Frappe-Rental/figures/handover.png)

![Inbox](/Frappe-Rental/figures/inbox.png)

![Settings](/Frappe-Rental/figures/settings.png)

The figures are regenerated from a demo site with `scripts/cloud-bench.sh manual 16`.
