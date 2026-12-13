---
title: "Set up what you rent"
sidebar:
  order: 2
---

A **Rental Type** is the rule book for one kind of rental. You create it in the Desk with no code, and every later step (pricing, booking, handover, billing) follows its switches.

## Start from a starter setup

Open **Rental Type** in the Desk, press **Import Starter Setup** and pick one:

| Starter | What it sets up |
|---|---|
| Hall | Billed per hour, deposit, check-in and return inspection |
| Car | Billed per day, serial number per car, kilometre meter with an allowance, contract and deposit |
| Tool Pool | Billed per day, pooled quantity, deposit |
| Copier | Two types, **Black and White** and **Colour**, billed monthly with one page counter per machine |
| Guard Post | Service billed per hour, each guard is a person unit, monthly billing |
| Cleaning Site | Service billed monthly, daily visits |

Importing never changes a type that already exists, so it is safe to run twice. A new starter is just a new file in the app's `rental_setup/starters` folder.

## The main switches

The top of the form holds what most people need: **Mode**, **Billing Unit** and **Step**, **Identification**, **Pricing**, the booking rules and the steps (deposit, contract, hold, check-in, return inspection). Everything else sits in collapsed sections that you open only when you need them: accounting, recurring billing, meter, visits, handover checklist, label words, print formats.

- **Identification**: *None* (one thing, no tracking), *Serial* (each unit is a Serial No), *Pooled* (a quantity), *Person* (a guard or cleaner linked to an Employee).
- **Meter Kind**: a machine has one counter. A copier that prints in colour and in black and white is two units, one per kind.
- **Label words**: say *Hall* or *Machine* instead of *Unit* on the screens.

## Where things are kept

- The **Item** has a **Rental Type** field. Setting it offers the item for rent.
- Stock leaves a **Warehouse**; the unit is deployed to a **Location**. Both are the native ERPNext records. A Location also holds the rental company, timezone and cost center.
- **Rental Settings** is the single place for company, accounts, late fees and branding. Advanced sections are collapsed.

## Serial numbers on ERPNext 16

ERPNext 16 has a Stock Settings switch for serial numbers. The app turns it on when it installs.
