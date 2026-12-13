---
title: "Printers and copiers"
sidebar:
  order: 7
---

For companies that lease machines and charge for pages. Open **Catalog > Machines**. It has three tabs: **Brands and models**, **Spare parts**, **Invoice line text**.

## Set up once

1. **Brands and models.** The common brands (Kyocera, Xerox, Canon, HP, Ricoh, Sharp, Konica Minolta and more) are loaded on install. Add your own brand or model here.
2. **Spare parts.** Toners by colour, drum, fuser, rollers, transfer belt, waste box, maintenance kit. Map each to the ERPNext stock Item you really keep, or press *Make Item*. Mapped parts can be used on visits and tasks.
3. **Invoice line text.** A template for the text of each invoice line, with placeholders in curly braces. There is one for the *Rent line* and one for the *Over-use line (extra copies)*. The page warns while you type an unknown placeholder.

## Add a machine

A machine is a **Unit** (Catalog > Units) with a *Print type* (Mono or Colour), a *Brand* and a *Model*; picking a model fills the print type. Each machine has one **meter** of kind *Pages*. A contract can hold mono and colour machines together.

## Price the contract

On the contract's *Allocations* tab each machine row has its own **rent**, **allowance** and **over-use rate**. Leave a value empty to use the contract's. For example a colour machine can have 500 free pages at 0.50 a page, and a mono machine 2,000 at 0.10, on one contract.

Choose the **invoice layout** on the contract:

| Layout | You get |
|---|---|
| Standard | The usual invoices |
| Per machine | One rent invoice and one over-use invoice for each machine |
| Rent and over copies separate | One rent invoice for the contract and one over-use invoice with a row per machine |
| Combined | One invoice with rent rows and over-use rows |

Rent is billed in advance or in arrears (the billing plan's timing). Over-use is billed only after its period ends, on the invoice, never on the Sales Order.

## Renewal with new prices

The contract's **Renewal** tab shows each machine's current and proposed rent, allowance and over-use rate. Rent follows the indexation percent; allowance and rates stay unless you edit them. Accepting creates the new term and a comment naming what changed.

## Limits

- Splitting over-use per machine needs per-machine terms or per-unit scope. A pooled allowance gives one charge for the whole contract.
- Reports for machines are in **Reports > Business reports**.
