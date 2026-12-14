---
title: "Your first booking in ten minutes"
sidebar:
  order: 0
---

This page takes a fresh site from nothing to a confirmed booking. You need ERPNext installed with a Company (the ERPNext setup wizard makes one) and the Frappe Rental app installed.

## 1. Install the app

```
bench get-app https://github.com/BishoyGH/Frappe-Rental
bench --site <site> install-app frappe_rental
```

The install creates the rental accounts, the Rented Out warehouse, the roles and the Rental workspace in the Desk.

## 2. Load the sample data (one minute)

```
bench --site <site> execute frappe_rental.services.setup.sample_data.seed_demo
```

This creates the six starter setups (Hall, Car, Tool Pool, Copier, Guard Post, Cleaning Site), one rate card, one item and the units for each, a customer called *Sample Customer* and a draft Hall order. Running it again changes nothing. To start from your own data instead, skip this step and use **Import Starter Setup** on the Rental Type list.

## 3. Book something (three minutes)

1. Open **/rental** and look at **Today**. The sidebar lists the screens and the native lists.
2. Open **New booking**.
3. *What*: choose *Sample Customer*, the type *Hall* and the item *Main hall*. Press **Next**.
4. *Dates*: pick a start at 18:00 and an end at 22:00 on the same day, three days from now. Press **Check**. The free units and the price from the rate card appear.
5. *Confirm*: press **Confirm**. The order page opens with status *Confirmed*, a billing schedule and the hall reserved: four hours at 400 is 1,600.

A type that needs signed terms (the Car) asks for the signature first: save the draft, press **Sign** on the order page, then **Confirm**. A type that needs a deposit asks for it before confirming.

![New booking, step 3](/Frappe-Rental/figures/book-3.png)

![The confirmed order](/Frappe-Rental/figures/order.png)

## 4. Hand over and invoice (three minutes)

1. On the order press **Handover**, tick the checklist, tick the checklist and press **Complete**. The order is now *Active*.
2. The daily job makes the **Sales Invoice** when the schedule row falls due (see *Billing* on the order in the Desk); take the payment there. Nothing is invoiced before it is due.
3. On return open **Handover**, choose *Return* and complete it. Any extra charge (late fee, damage, extra use on a metered type) waits in the **Inbox** for a manager's approval, then joins the next invoice.

## Where next

[The ideas behind the app](/Frappe-Rental/manual/01-concepts/) explains the words. [Six scenarios](/Frappe-Rental/manual/06-scenarios/) shows a hall, a car, a tool, copiers, a guard post and a cleaning site from start to invoice.
