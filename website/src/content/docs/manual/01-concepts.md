---
title: "The ideas behind the app"
sidebar:
  order: 1
---

Read this page once. Every later page uses these words.

## What Frappe Rental does

Frappe Rental lets you **rent out anything that has a time range**: a camera for two days, a flat for a year, a photographer for an afternoon, a copier on a monthly lease. It sits on top of ERPNext, so every bill is an ERPNext Sales Invoice and every payment an ERPNext Payment Entry.

## The things you rent

| Word | Plain meaning | Example |
|---|---|---|
| **Item type** | The rules for a kind of rental: billing unit, buffers, deposit, cancellation. | Camera: billed per day, deposit required |
| **Item** | What the customer sees and books. | Canon R6 camera kit |
| **Unit** | One real thing you own, or one provider. | CAM-01, CAM-02, CAM-03 |
| **Rate card** | The price list: rates per hour, day, week, month, with seasons and discounts. It can also hold a default price per machine kind (for example colour and black and white) and overage tiers. The price is copied onto the order line, so you can change it per customer. | EGP 600 per day |

One **item** has many **units**. A customer books the item; the app picks a free unit. Nobody types a price: the rate card works it out.

## The people and promises

| Word | Plain meaning |
|---|---|
| **Customer** | An ERPNext Customer. One record serves rentals, invoices and statements. |
| **Rental Order** | One document for the reservation and the agreement: customer, period (or open-ended), lines, billing schedule, deposit and an optional contract tab with terms. It moves through *Draft, Hold, Confirmed, Active, Completed* (or *Cancelled*). See [Rental Orders and billing](/Frappe-Rental/manual/03-rental-orders/). |

## How a rental flows

1. **Check** what is free for the dates (Availability or Calendar).
2. **Order**: save a draft, or hold the units for a short time.
3. **Confirm** the order. The units are reserved and the billing schedule is planned.
4. **Hand over** (rent starts at handover for lines supplied after signing), then take it back.
5. **Invoice** and collect payment. A deposit is held and released.

## Where things live

The app has its own screen at **/rental** (the *staff app*) and the normal ERPNext **Desk** for accounting and full records. The staff app is being rebuilt on native Frappe and ERPNext documents: for now it shows a home page and the shell (sidebar, theme, language), and the working screens return step by step. See [Native-first decisions](/Frappe-Rental/manual/14-native-swap-decisions/) for what is native and what stays ours.
