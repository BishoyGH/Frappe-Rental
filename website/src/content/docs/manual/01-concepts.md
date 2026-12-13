---
title: "The ideas behind the app"
sidebar:
  order: 1
---

Read this page once. Every later page uses these words.

## What Frappe Rental does

Frappe Rental lets you **rent out anything that has a time range**: a camera for two days, a flat for a year, a photographer for an afternoon, a copier on a monthly lease. It sits on top of ERPNext, so every booking can become an ERPNext Sales Order and every bill an ERPNext Sales Invoice.

## The things you rent

| Word | Plain meaning | Example |
|---|---|---|
| **Item type** | The rules for a kind of rental: billing unit, buffers, deposit, cancellation. | Camera: billed per day, deposit required |
| **Item** | What the customer sees and books. | Canon R6 camera kit |
| **Unit** | One real thing you own, or one provider. | CAM-01, CAM-02, CAM-03 |
| **Rate card** | The price list: rates per hour, day, week, month, with seasons and discounts. | EGP 600 per day |

One **item** has many **units**. A customer books the item; the app picks a free unit. Nobody types a price: the rate card works it out.

## The people and promises

| Word | Plain meaning |
|---|---|
| **Customer** | An ERPNext Customer. One record serves rentals, invoices and statements. |
| **Booking** | A reservation of one or more units for a time range. It moves through *Draft, Hold, Confirmed, Checked out, Returned, Closed* (or *Cancelled*). |
| **Contract** | A longer agreement that can cover many bookings, a billing plan, allowances and renewals. |

## How a rental flows

1. **Check** what is free for the dates (Availability or Calendar).
2. **Book**: save a draft, or hold the unit for a short time.
3. **Confirm** the booking. The unit is now reserved and a Sales Order exists.
4. **Hand over** the unit, then **take it back** and inspect it.
5. **Invoice** and collect payment. A deposit is held and released.

## Where things live

The app has its own screen at **/rental** (the *staff app*) for daily work, and the normal ERPNext **Desk** for accounting and full records. The sidebar of the staff app is grouped:

| Group | What is in it |
|---|---|
| (top) | Dashboard, Getting started |
| Rentals | Today board, Bookings, Calendar, Availability, Quotes, Handovers, Overbooked, Blocks, Mobile today, My jobs |
| Contracts | Contracts, Bulk contracts, Amendment approvals, Clause library, Contract profit, Review queue, Unit expiry, Document verification |
| Billing and cash | Billing calendar, Cash drawer, Write off, Deferred revenue, Overdue risk, Provider payouts, Gift cards, Approvals, Accounting export |
| Catalog | Items, Units, Customers, Reviews, Customer issues, Spare parts, Machines, Meters |
| Pricing | Rate cards, Rate rules, Pricing rules, Demand pricing, Seasons, Bulk price, Price changes, Price simulator, Price vs demand |
| Staff and services | Time entry, Time requests, Guarding, Cleaning, Staff load, Housekeeping |
| Reports | Business reports, Report builder, Margin per unit, Scheduled reports, Activity feed, Audit trail |
| Setup | Item types, Template gallery, Industries, Booking widget, Email templates, Import data, Webhooks, API access, Notification log, Archive, System status |
| (bottom) | Help, Settings |

Click a group title to open or close it. The group that holds the current page is always open.

![The sidebar with every group open.](/Frappe-Rental/figures/side-top.en.png)

## The example business

Every tutorial uses **Nile Rentals**, a small company in Cairo. The names and prices are made up, so you can repeat every step on a practice site.

| Item | Units | Price |
|---|---|---|
| Canon R6 camera kit | CAM-01, CAM-02, CAM-03 | 600 per day |
| Epson projector | PRJ-01, PRJ-02 | 250 per day |

Customers: Sara Mahmoud (wedding photographer), Nile Studios (film studio), Omar Khaled (event organiser), Mona Adel (teacher).

> The screenshots come from a practice site whose currency is USD. Your own site shows your own currency.
