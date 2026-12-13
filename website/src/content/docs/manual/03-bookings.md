---
title: "Check availability and make a booking"
sidebar:
  order: 3
---

## Find what is free (Rentals > Availability)

Use this when a customer asks "do you have a camera from the 14th to the 16th?".

1. Open **Availability**.
2. Set **From** and **To**. Choose a **Type** and **Location** to narrow the search, and **Qty** for how many units.
3. Press **Search**. The result lists the free units with their price for those dates.

![Type, From, To, Location, Qty and Search.](/Frappe-Rental/figures/avail-dates.en.png)

![Free units with their price.](/Frappe-Rental/figures/avail-results.en.png)

If nothing is free, change the dates, remove the Location, or look at the [Calendar](/Frappe-Rental/manual/05-calendar-board/) to see who has the unit.

## Create a booking (Rentals > Bookings)

1. Open **Bookings** and press **Create** (top right). The list shows every booking with its ID, customer, item, dates, status and total; the filters above it search by ID or customer, status, type, location, source and dates.

   ![The Bookings list. Create is at the top right.](/Frappe-Rental/figures/book-create-btn.en.png)

2. **Customer**: type a few letters and pick the customer.

   ![Pick the customer.](/Frappe-Rental/figures/book-new-customer.en.png)

3. **Item type** and **From / To**. *Location* and *Quote in another currency* are optional.

   ![Item type and dates.](/Frappe-Rental/figures/book-new-dates.en.png)

4. Under **Items**, type the item name in the first box and pick it. Leave **Unit (optional)** empty: the app assigns a free unit. The next boxes are the quantity and an optional group label. **Add item** adds another row.

   ![Choose the item and leave Unit empty.](/Frappe-Rental/figures/book-new-item.en.png)

5. The **Price** panel on the right shows the rate, taxes and **Total** as soon as the customer, dates and item are set. Nobody types the price.

   ![A filled booking with its price on the right.](/Frappe-Rental/figures/book-new-filled.en.png)

6. Press **Save draft** to keep it without reserving, or **Save and hold** to reserve the unit while the customer decides.

### Draft or hold?

| | Draft | Hold |
|---|---|---|
| Reserves the unit | No | Yes, until the hold expires |
| Use it for | A note you will finish later | A customer who is still deciding |

A hold has an expiry time on the booking (**Hold expires**). When it passes the unit is free again.

## Work with a booking

The booking page shows the status next to the number. The buttons at the top depend on the status.

![A booking on hold: Release hold and Confirm.](/Frappe-Rental/figures/bd-hold.en.png)

| Status | Buttons |
|---|---|
| Hold | Print, Book again, Save as template, Split or merge, **Release hold**, **Confirm** |
| Confirmed | Print, Book again, Save as template, **Cancel**, **Create invoice** |

- **Confirm** turns a hold into a final booking and creates the ERPNext Sales Order.
- **Release hold** frees the unit and stops the booking.
- **Cancel** stops a confirmed booking. The app shows what will be refunded or kept under the cancellation policy before you accept.
- **Book again** opens a new booking with the same customer and items for new dates.
- **Save as template** keeps the item list for reuse.

### The tabs

| Tab | What it shows |
|---|---|
| Overview | Customer, dates, items and the right-hand panel: **Summary**, **Deposit**, **Linked** documents, **Activity** |
| Items | The lines, units and quantities |
| Billing | Invoices and payments |
| Deposit & damage | The deposit held, and damage found at return |
| Payment plan | Instalments |
| Changes | Every amendment |
| Payers | Who pays, when several people split the bill |
| Parts | Spare parts used |
| Messages | Notes and messages to the customer |
| Files, Documents | Attachments and customer documents |
| Handover | Hand-out and return records |

![The tabs of a confirmed booking.](/Frappe-Rental/figures/bd-tabs.en.png)

## Quotes

**Rentals > Quotes** holds offers you send before a booking exists. A customer can accept a quote through a public link, which creates the booking.

## Check yourself

- The Bookings list shows the new booking with status *Draft* or *Hold*.
- The Calendar shows a coloured bar for it on the unit.
