---
title: "First day: install and set up"
sidebar:
  order: 2
---

By the end of this page you will have an item, its units, a price and a customer, ready to book.

## 1. Install

Frappe Rental needs **ERPNext on the same site**. It runs on Frappe and ERPNext v15 and v16 with the same commands.

```
bench get-app https://github.com/BishoyGH/Frappe-Rental
bench --site <your-site> install-app frappe_rental
```

Open `https://<your-site>/rental` and sign in with an ERPNext user. A user needs a Rental role: see [Roles](/Frappe-Rental/manual/10-admin/).

## 2. Follow the Getting started checklist

Open **Getting started** (top of the sidebar). It lists seven steps and ticks each one as you finish it:

1. Create a Rental Type
2. Create a Rate Card
3. Create a Rental Item
4. Add Rental Units
5. Create your first Booking
6. Set up a Staff Alert
7. Create a Contract

![The setup checklist and the quick start chips.](/Frappe-Rental/figures/getting-started.en.png)

### Shortcut: quick start by business type

Under the checklist, **Quick start by business type** installs ready-made item types and one sample item for each. Press a chip such as *Equipment and tools* or *Photo and video studio*. It is safe to press twice. For the full list of 158 industries, see **Setup > Industries** and **Setup > Template gallery**.

If you use a quick start, skip steps 3 to 6 below, then change the sample names and prices to yours.

## 3. Create the item type (Setup > Item types)

An item type holds the rules. For Nile Rentals the camera type has **Kind** *Resource* and **Billing unit** *Day*; tick *Deposit* and *Handover* if you want them.

![The Item type form: booking rules and what the type needs.](/Frappe-Rental/figures/items-new.en.png)

The tick boxes under **Needs** switch features on for this type: *Hold before confirm, Deposit, Contract, Handover, Return inspection*.

## 4. Create the rate card (Pricing > Rate cards)

Press **New**. Give the card a **Name** and a **Currency**, then press **Add rate** and enter *Unit* = Day, *Rate* = 600. The other columns (*From units*, *To units*, *Valid from*, *Season*, *Customer group*) are for discounts and seasons; leave them empty for now.

## 5. Add the item (Catalog > Items)

Press **New**. The form has six fields.

![Name, Item type, Location, Rate card, Capacity and Show on website.](/Frappe-Rental/figures/items-new-fields.en.png)

| Field | Enter |
|---|---|
| Name | Canon R6 camera kit |
| Item type | Camera |
| Location | Optional: where it is kept |
| Rate card | The card from step 4 |
| Capacity (people) | Only for rooms and venues |
| Show on website | Tick to publish it in the public catalogue |

Press **Save** (top right).

## 6. Add the units (Catalog > Units)

Press **New** once for each real camera kit.

| Field | Enter |
|---|---|
| Name | CAM-01 |
| Item | Canon R6 camera kit |
| Status | Leave as it is |
| Barcode, NFC tag, Serial No | Optional: used to find the unit at handover |
| Quantity (pooled) | Only when you rent a pool, such as 200 chairs, as one unit |

Repeat for CAM-02 and CAM-03. Prove it worked: the **Units** list shows three rows under the item.

![The Units list.](/Frappe-Rental/figures/units-list.en.png)

## 7. Add a customer (Catalog > Customers)

Search first: the list's search box finds existing customers, so you do not create a duplicate. Press **New**, fill in **Name**, **Type** (Individual or Company), **Group** and **Territory**, then **Save**. Customers are ordinary ERPNext Customers.

## Check yourself

- The Items list shows your item with its rate card.
- The Units list shows every unit with status *Available*.
- The Getting started checklist shows steps 1 to 4 done.

Next: [Make a booking](/Frappe-Rental/manual/03-bookings/).
