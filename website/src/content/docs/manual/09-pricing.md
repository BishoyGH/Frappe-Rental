---
title: "Prices and discounts"
sidebar:
  order: 9
---

Nobody types a price on a booking. The price comes from the **rate card** of the item, adjusted by the rules below. Everything is in the **Pricing** group.

| Screen | What it controls |
|---|---|
| Rate cards | The base rates per hour, day, week or month. Columns allow *From units / To units* (long-rental discounts), *Valid from / to*, *Weekdays*, *Season* and *Customer group*, so one card can hold every price. |
| Seasons | Named date ranges (high season, holidays) that rate rows can point to. Holidays can be imported. |
| Pricing rules | Promo codes, early-bird and last-minute discounts, length-of-stay discounts, packages. |
| Demand pricing | Prices that rise or fall with occupancy. |
| Rate rules | What an hour of staff work costs (services). |
| Bulk price | Change many prices at once, with a preview before you apply. |
| Price changes | The log of every change, with rollback. |
| Price simulator | Try a booking against the rules and see how the price is built. |
| Price vs demand | Compare prices with how often the item is booked. |

## Worked example: three days of camera

The camera rate card has 600 per day. A booking from 16 December 10:00 to 19 December 10:00 is **3 x Day**, so the total is 1,800. The *Items* table of the booking shows it as `3 x Day, rate 600, amount 1,800`.

## Check yourself

Open **Price simulator**, pick the item and dates, and confirm the total matches the booking's price panel.
